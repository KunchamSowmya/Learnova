
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    Course,
    Enrollment,
    Assessment,
    Question,
    Submission,
    Response,
    Result
)
from app.schemas import (
    AssessmentCreate,
    AssessmentResponse,
    QuestionCreate,
    QuestionResponse,
    AssessmentSubmit,
    AIQuestionGenerate,
    QuestionUpdate,
    QuestionReview
)
from app.security import require_role, get_current_user
from app.services.ai_service import generate_questions


router = APIRouter(
    prefix="/assessments",
    tags=["Assessments"]
)


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_utc_datetime(value):
    """Convert database datetime into timezone-aware UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def get_remaining_seconds(submission, assessment):
    """Calculate remaining assessment time using the server timestamp."""
    started_at = get_utc_datetime(submission.started_at)

    deadline = started_at + timedelta(
        minutes=assessment.duration_minutes
    )

    now = datetime.now(timezone.utc)

    remaining = max(
        0,
        int((deadline - now).total_seconds())
    )

    return remaining, deadline


def expire_submission(submission, db):
    """Mark an unfinished assessment as expired."""
    submission.status = "expired"
    db.commit()


def check_student_enrollment(db, student_id, course_id):
    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == student_id,
        Enrollment.course_id == course_id
    ).first()

    if not enrollment:
        raise HTTPException(
            status_code=403,
            detail="You are not enrolled in this course"
        )

    return enrollment


def get_assessment_or_404(db, assessment_id):
    assessment = db.query(Assessment).filter(
        Assessment.id == assessment_id
    ).first()

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    return assessment


def check_instructor_ownership(db, assessment, instructor_id):
    course = db.query(Course).filter(
        Course.id == assessment.course_id
    ).first()

    if not course or course.instructor_id != instructor_id:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to manage this assessment"
        )


# --------------------------------------------------
# 1. CREATE ASSESSMENT
# --------------------------------------------------

@router.post(
    "/course/{course_id}",
    response_model=AssessmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_assessment(
    course_id: int,
    assessment_data: AssessmentCreate,
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can create assessments only for your own courses"
        )

    if assessment_data.total_marks <= 0:
        raise HTTPException(
            status_code=400,
            detail="Total marks must be greater than zero"
        )

    if assessment_data.duration_minutes <= 0:
        raise HTTPException(
            status_code=400,
            detail="Duration must be greater than zero"
        )

    if (
        assessment_data.passing_marks < 0
        or assessment_data.passing_marks > assessment_data.total_marks
    ):
        raise HTTPException(
            status_code=400,
            detail="Passing marks must be between zero and total marks"
        )

    assessment = Assessment(
        course_id=course_id,
        created_by_id=current_user.id,
        title=assessment_data.title,
        duration_minutes=assessment_data.duration_minutes,
        passing_marks=assessment_data.passing_marks,
        total_marks=assessment_data.total_marks,
        is_published=False,
        results_released=False
    )

    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    return assessment


# --------------------------------------------------
# 2. GET ASSESSMENTS FOR A COURSE
# --------------------------------------------------

@router.get("/course/{course_id}")
def get_course_assessments(
    course_id: int,
    search: str | None = Query(default=None, min_length=1, max_length=100),
    is_published: bool | None = Query(default=None),
    results_released: bool | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List course assessments with title search and status filters."""
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    query = db.query(Assessment).filter(
        Assessment.course_id == course_id
    )

    if current_user.role == "student":
        check_student_enrollment(
            db,
            current_user.id,
            course_id
        )

        # Students must never see unpublished assessments.
        query = query.filter(
            Assessment.is_published == True
        )

    elif current_user.role == "instructor":
        if course.instructor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Access denied"
            )

    elif current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    if search and search.strip():
        query = query.filter(
            Assessment.title.ilike(f"%{search.strip()}%")
        )

    # Do not allow a student-supplied filter to expose unpublished items.
    if is_published is not None and current_user.role != "student":
        query = query.filter(
            Assessment.is_published == is_published
        )

    if results_released is not None:
        query = query.filter(
            Assessment.results_released == results_released
        )

    return query.order_by(Assessment.id.desc()).all()


# --------------------------------------------------
# 3. ADD MANUAL MCQ QUESTION
# --------------------------------------------------

@router.post(
    "/{assessment_id}/questions",
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED
)
def add_question(
    assessment_id: int,
    question_data: QuestionCreate,
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    assessment = get_assessment_or_404(
        db,
        assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Cannot add questions to a published assessment"
        )

    options = [
        option.strip()
        for option in question_data.options
    ]

    if len(options) != 4:
        raise HTTPException(
            status_code=400,
            detail="Exactly four options are required"
        )

    if any(not option for option in options):
        raise HTTPException(
            status_code=400,
            detail="Options cannot be empty"
        )

    if len(options) != len(set(options)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate options are not allowed"
        )

    correct_answer = question_data.correct_answer.strip()

    if correct_answer not in options:
        raise HTTPException(
            status_code=400,
            detail="Correct answer must match one of the options"
        )

    difficulty = question_data.difficulty.lower()

    if difficulty not in ["easy", "medium", "hard"]:
        raise HTTPException(
            status_code=400,
            detail="Difficulty must be easy, medium or hard"
        )

    if question_data.marks <= 0:
        raise HTTPException(
            status_code=400,
            detail="Question marks must be greater than zero"
        )

    existing_marks = db.query(Question).filter(
        Question.assessment_id == assessment_id
    ).all()

    current_marks = sum(
        question.marks
        for question in existing_marks
    )

    if current_marks + question_data.marks > assessment.total_marks:
        raise HTTPException(
            status_code=400,
            detail="Question marks exceed assessment total marks"
        )

    question = Question(
        assessment_id=assessment_id,
        topic=question_data.topic.strip(),
        question_text=question_data.question_text.strip(),
        options=options,
        correct_answer=correct_answer,
        explanation=question_data.explanation,
        difficulty=difficulty,
        marks=question_data.marks,
        approval_status="approved"
    )

    db.add(question)
    db.commit()
    db.refresh(question)

    return question


# --------------------------------------------------
# 4. GET QUESTIONS FOR INSTRUCTOR
# --------------------------------------------------

@router.get("/{assessment_id}/questions")
def get_assessment_questions(
    assessment_id: int,
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    assessment = get_assessment_or_404(
        db,
        assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    return db.query(Question).filter(
        Question.assessment_id == assessment_id
    ).order_by(Question.id).all()


# --------------------------------------------------
# 5. PUBLISH ASSESSMENT
# --------------------------------------------------

@router.post("/{assessment_id}/publish")
def publish_assessment(
    assessment_id: int,
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    assessment = get_assessment_or_404(
        db,
        assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Assessment is already published"
        )

    questions = db.query(Question).filter(
        Question.assessment_id == assessment_id
    ).all()

    if not questions:
        raise HTTPException(
            status_code=400,
            detail="Add questions before publishing"
        )

    total_question_marks = sum(
        question.marks
        for question in questions
    )

    if total_question_marks != assessment.total_marks:
        raise HTTPException(
            status_code=400,
            detail="Question marks must equal assessment total marks"
        )

    if any(
        question.approval_status != "approved"
        for question in questions
    ):
        raise HTTPException(
            status_code=400,
            detail="All questions must be approved before publishing"
        )

    assessment.is_published = True

    db.commit()

    return {
        "message": "Assessment published successfully",
        "assessment_id": assessment.id
    }


# --------------------------------------------------
# 6. RELEASE RESULTS
# --------------------------------------------------

@router.post("/{assessment_id}/release-results")
def release_results(
    assessment_id: int,
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    assessment = get_assessment_or_404(
        db,
        assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if not assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Publish the assessment before releasing results"
        )

    if assessment.results_released:
        raise HTTPException(
            status_code=400,
            detail="Results have already been released"
        )

    assessment.results_released = True

    db.commit()

    return {
        "message": "Assessment results released successfully"
    }


# --------------------------------------------------
# 7. START OR RESUME ASSESSMENT
# --------------------------------------------------

@router.post("/{assessment_id}/start")
def start_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    # Lock the assessment row while checking/creating an attempt.
    # This helps prevent simultaneous start requests creating duplicates.
    assessment = db.query(Assessment).filter(
        Assessment.id == assessment_id,
        Assessment.is_published == True
    ).with_for_update().first()

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found or not published"
        )

    check_student_enrollment(
        db,
        current_user.id,
        assessment.course_id
    )

    existing = db.query(Submission).filter(
        Submission.assessment_id == assessment_id,
        Submission.student_id == current_user.id
    ).with_for_update().first()

    if existing:
        if existing.status == "submitted":
            raise HTTPException(
                status_code=409,
                detail="You have already submitted this assessment"
            )

        if existing.status == "expired":
            raise HTTPException(
                status_code=409,
                detail="Your assessment attempt has expired"
            )

        if existing.status == "in_progress":
            remaining, deadline = get_remaining_seconds(
                existing,
                assessment
            )

            if remaining <= 0:
                expire_submission(existing, db)

                raise HTTPException(
                    status_code=409,
                    detail="Assessment time has expired"
                )

            return {
                "message": "Resuming existing assessment",
                "submission_id": existing.id,
                "started_at": existing.started_at,
                "duration_minutes": assessment.duration_minutes,
                "remaining_seconds": remaining,
                "deadline": deadline.isoformat()
            }

        raise HTTPException(
            status_code=409,
            detail="This assessment attempt cannot be resumed"
        )

    submission = Submission(
        assessment_id=assessment_id,
        student_id=current_user.id,
        started_at=datetime.now(timezone.utc),
        status="in_progress"
    )

    db.add(submission)
    db.commit()
    db.refresh(submission)

    remaining, deadline = get_remaining_seconds(
        submission,
        assessment
    )

    return {
        "message": "Assessment started successfully",
        "submission_id": submission.id,
        "started_at": submission.started_at,
        "duration_minutes": assessment.duration_minutes,
        "remaining_seconds": remaining,
        "deadline": deadline.isoformat()
    }


# --------------------------------------------------
# 8. GET QUESTIONS DURING STUDENT ATTEMPT
# --------------------------------------------------

@router.get("/{assessment_id}/attempt/questions")
def get_attempt_questions(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    assessment = db.query(Assessment).filter(
        Assessment.id == assessment_id,
        Assessment.is_published == True
    ).first()

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found or not published"
        )

    check_student_enrollment(
        db,
        current_user.id,
        assessment.course_id
    )

    submission = db.query(Submission).filter(
        Submission.assessment_id == assessment_id,
        Submission.student_id == current_user.id
    ).first()

    if not submission or submission.status != "in_progress":
        raise HTTPException(
            status_code=403,
            detail="Start an assessment before viewing questions"
        )

    remaining, deadline = get_remaining_seconds(
        submission,
        assessment
    )

    if remaining <= 0:
        expire_submission(submission, db)

        raise HTTPException(
            status_code=409,
            detail="Assessment time has expired"
        )

    questions = db.query(Question).filter(
        Question.assessment_id == assessment_id,
        Question.approval_status == "approved"
    ).order_by(Question.id).all()

    if not questions:
        raise HTTPException(
            status_code=400,
            detail="No approved questions found"
        )

    # Never return correct_answer or explanation to the student here.
    safe_questions = [
        {
            "id": question.id,
            "topic": question.topic,
            "question_text": question.question_text,
            "options": question.options,
            "difficulty": question.difficulty,
            "marks": question.marks
        }
        for question in questions
    ]

    return {
        "assessment_id": assessment.id,
        "submission_id": submission.id,
        "remaining_seconds": remaining,
        "deadline": deadline.isoformat(),
        "questions": safe_questions
    }


# --------------------------------------------------
# 9. SUBMIT ASSESSMENT AND AUTO-GRADE
# --------------------------------------------------

@router.post("/{assessment_id}/submit")
def submit_assessment(
    assessment_id: int,
    payload: AssessmentSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    assessment = db.query(Assessment).filter(
        Assessment.id == assessment_id,
        Assessment.is_published == True
    ).first()

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found or not published"
        )

    check_student_enrollment(
        db,
        current_user.id,
        assessment.course_id
    )

    submission = db.query(Submission).filter(
        Submission.assessment_id == assessment_id,
        Submission.student_id == current_user.id
    ).with_for_update().first()

    if not submission:
        raise HTTPException(
            status_code=404,
            detail="Start the assessment before submitting"
        )

    if submission.status == "submitted":
        raise HTTPException(
            status_code=409,
            detail="You have already submitted this assessment"
        )

    if submission.status == "expired":
        raise HTTPException(
            status_code=409,
            detail="This assessment attempt has expired"
        )

    if submission.status != "in_progress":
        raise HTTPException(
            status_code=409,
            detail="Invalid assessment submission status"
        )

    now = datetime.now(timezone.utc)

    remaining, deadline = get_remaining_seconds(
        submission,
        assessment
    )

    if remaining <= 0:
        expire_submission(submission, db)

        raise HTTPException(
            status_code=409,
            detail="Assessment time has expired"
        )

    questions = db.query(Question).filter(
        Question.assessment_id == assessment_id,
        Question.approval_status == "approved"
    ).all()

    if not questions:
        raise HTTPException(
            status_code=400,
            detail="No approved questions found"
        )

    submitted_ids = [
        answer.question_id
        for answer in payload.answers
    ]

    if len(submitted_ids) != len(set(submitted_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate question IDs are not allowed"
        )

    question_map = {
        question.id: question
        for question in questions
    }

    for answer in payload.answers:
        if answer.question_id not in question_map:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid question ID: {answer.question_id}"
            )

        question = question_map[answer.question_id]

        if answer.selected_answer not in question.options:
            raise HTTPException(
                status_code=400,
                detail="Selected answer is not a valid option"
            )

    answer_map = {
        answer.question_id: answer.selected_answer
        for answer in payload.answers
    }

    score = 0

    try:
        for question in questions:
            selected_answer = answer_map.get(
                question.id,
                ""
            )

            is_correct = (
                selected_answer == question.correct_answer
            )

            if is_correct:
                score += question.marks

            response = Response(
                submission_id=submission.id,
                question_id=question.id,
                selected_answer=selected_answer,
                is_correct=is_correct
            )

            db.add(response)

        percentage = round(
            (score / assessment.total_marks) * 100,
            2
        )

        passed = score >= assessment.passing_marks

        result = Result(
            submission_id=submission.id,
            score=score,
            percentage=percentage,
            passed=passed
        )

        submission.status = "submitted"
        submission.submitted_at = now

        db.add(result)
        db.commit()
        db.refresh(result)

        if assessment.results_released:
            return {
                "message": "Assessment submitted successfully",
                "score": result.score,
                "total_marks": assessment.total_marks,
                "percentage": result.percentage,
                "passed": result.passed
            }

        return {
            "message": "Assessment submitted successfully",
            "result_status": "Awaiting instructor release",
            "details": "Your result has been calculated and saved."
        }

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# 10. GENERATE AI QUESTIONS
# --------------------------------------------------

@router.post("/{assessment_id}/generate-ai-questions")
def generate_ai_questions(
    assessment_id: int,
    data: AIQuestionGenerate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    assessment = get_assessment_or_404(
        db,
        assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Cannot generate questions for a published assessment"
        )

    difficulty = data.difficulty.lower()

    if difficulty not in ["easy", "medium", "hard"]:
        raise HTTPException(
            status_code=400,
            detail="Difficulty must be easy, medium or hard"
        )

    if data.number_of_questions < 1 or data.number_of_questions > 20:
        raise HTTPException(
            status_code=400,
            detail="Generate between 1 and 20 questions at a time"
        )

    try:
        result = generate_questions(
            data.topic,
            difficulty,
            data.number_of_questions
        )

        generated = result.get("questions", [])

        if len(generated) != data.number_of_questions:
            raise ValueError(
                "AI returned an unexpected number of questions"
            )

        saved_questions = []

        for item in generated:
            options = item.get("options")
            correct_answer = item.get("correct_answer")
            question_text = item.get("question_text")

            if not isinstance(options, list) or len(options) != 4:
                raise ValueError(
                    "AI returned an invalid set of options"
                )

            if not all(
                isinstance(option, str) and option.strip()
                for option in options
            ):
                raise ValueError(
                    "AI returned empty or invalid options"
                )

            options = [
                option.strip()
                for option in options
            ]

            if len(set(options)) != 4:
                raise ValueError(
                    "AI returned duplicate options"
                )

            if correct_answer not in options:
                raise ValueError(
                    "AI returned an invalid correct answer"
                )

            if not isinstance(question_text, str) or not question_text.strip():
                raise ValueError(
                    "AI returned an empty question"
                )

            question = Question(
                assessment_id=assessment_id,
                topic=data.topic.strip(),
                question_text=question_text.strip(),
                options=options,
                correct_answer=correct_answer,
                explanation=item.get("explanation"),
                difficulty=difficulty,
                marks=1,
                approval_status="pending"
            )

            db.add(question)
            saved_questions.append(question)

        db.commit()

        return {
            "message": (
                "AI questions generated successfully. "
                "Instructor approval is required."
            ),
            "generated_count": len(saved_questions),
            "approval_status": "pending"
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=502,
            detail="AI question generation failed. Please try again."
        )


# --------------------------------------------------
# 11. EDIT AI-GENERATED QUESTION
# --------------------------------------------------

@router.put("/questions/{question_id}/edit")
def edit_ai_question(
    question_id: int,
    data: QuestionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    question = db.query(Question).filter(
        Question.id == question_id
    ).first()

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    assessment = get_assessment_or_404(
        db,
        question.assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Assessment is already published"
        )

    options = [
        option.strip()
        for option in data.options
    ]

    if len(options) != 4 or len(set(options)) != 4:
        raise HTTPException(
            status_code=400,
            detail="Exactly four unique options are required"
        )

    if any(not option for option in options):
        raise HTTPException(
            status_code=400,
            detail="Options cannot be empty"
        )

    correct_answer = data.correct_answer.strip()

    if correct_answer not in options:
        raise HTTPException(
            status_code=400,
            detail="Correct answer must be one of the options"
        )

    difficulty = data.difficulty.lower()

    if difficulty not in ["easy", "medium", "hard"]:
        raise HTTPException(
            status_code=400,
            detail="Difficulty must be easy, medium or hard"
        )

    if data.marks <= 0:
        raise HTTPException(
            status_code=400,
            detail="Question marks must be greater than zero"
        )

    other_questions = db.query(Question).filter(
        Question.assessment_id == assessment.id,
        Question.id != question.id
    ).all()

    other_marks = sum(
        item.marks
        for item in other_questions
    )

    if other_marks + data.marks > assessment.total_marks:
        raise HTTPException(
            status_code=400,
            detail="Question marks exceed assessment total marks"
        )

    question.topic = data.topic.strip()
    question.question_text = data.question_text.strip()
    question.options = options
    question.correct_answer = correct_answer
    question.explanation = data.explanation
    question.difficulty = difficulty
    question.marks = data.marks

    # Edited questions must be reviewed again.
    question.approval_status = "pending"

    db.commit()
    db.refresh(question)

    return {
        "message": "Question updated. Instructor approval is required.",
        "question_id": question.id,
        "approval_status": question.approval_status
    }


# --------------------------------------------------
# 12. APPROVE OR REJECT AI QUESTION
# --------------------------------------------------

@router.patch("/questions/{question_id}/review")
def review_ai_question(
    question_id: int,
    data: QuestionReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    question = db.query(Question).filter(
        Question.id == question_id
    ).first()

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    assessment = get_assessment_or_404(
        db,
        question.assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Assessment is already published"
        )

    if data.approval_status not in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Approval status must be approved or rejected"
        )

    question.approval_status = data.approval_status

    db.commit()

    return {
        "message": f"Question {data.approval_status} successfully",
        "question_id": question.id,
        "approval_status": question.approval_status
    }


# --------------------------------------------------
# 13. DELETE ASSESSMENT QUESTION
# --------------------------------------------------

@router.delete("/questions/{question_id}")
def delete_assessment_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    question = db.query(Question).filter(
        Question.id == question_id
    ).first()

    if not question:
        raise HTTPException(
            status_code=404,
            detail="Question not found"
        )

    assessment = get_assessment_or_404(
        db,
        question.assessment_id
    )

    check_instructor_ownership(
        db,
        assessment,
        current_user.id
    )

    if assessment.is_published:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete questions from a published assessment"
        )

    db.delete(question)
    db.commit()

    return {
        "message": "Question deleted successfully",
        "question_id": question_id
    }

# --------------------------------------------------
# 13. GET STUDENT ASSESSMENT RESULT
# --------------------------------------------------

@router.get("/{assessment_id}/result")
def get_student_result(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    assessment = db.query(Assessment).filter(
        Assessment.id == assessment_id,
        Assessment.is_published == True
    ).first()

    if not assessment:
        raise HTTPException(
            status_code=404,
            detail="Assessment not found"
        )

    check_student_enrollment(
        db,
        current_user.id,
        assessment.course_id
    )

    if not assessment.results_released:
        raise HTTPException(
            status_code=403,
            detail="Results have not been released yet"
        )

    submission = db.query(Submission).filter(
        Submission.assessment_id == assessment_id,
        Submission.student_id == current_user.id,
        Submission.status == "submitted"
    ).first()

    if not submission:
        raise HTTPException(
            status_code=404,
            detail="No submitted assessment found"
        )

    result = db.query(Result).filter(
        Result.submission_id == submission.id
    ).first()

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Result not found"
        )

    return {
        "message": "Result retrieved successfully",
        "assessment_id": assessment.id,
        "assessment_title": assessment.title,
        "score": result.score,
        "total_marks": assessment.total_marks,
        "percentage": result.percentage,
        "passed": result.passed,
        "evaluated_at": result.evaluated_at
    }

