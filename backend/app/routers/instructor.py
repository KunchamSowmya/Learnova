
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    Course,
    Enrollment,
    Assessment,
    Submission,
    Result,
    Response,
    Question
)
from app.security import require_role

router = APIRouter(
    prefix="/instructor",
    tags=["Instructor"]
)


# 1. INSTRUCTOR DASHBOARD
@router.get("/dashboard")
def instructor_dashboard(
    current_user: User = Depends(require_role("instructor"))
):
    return {
        "message": "Welcome to your instructor dashboard!",
        "instructor_name": current_user.full_name,
        "instructor_email": current_user.email,
        "role": current_user.role
    }


# 2. INSTRUCTOR COURSE-WISE ANALYTICS
@router.get("/analytics")
def instructor_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    courses = db.query(Course).filter(
        Course.instructor_id == current_user.id
    ).all()

    course_analytics = []

    for course in courses:

        enrollment_count = db.query(Enrollment).filter(
            Enrollment.course_id == course.id
        ).count()

        assessment_ids = [
            item.id for item in db.query(Assessment).filter(
                Assessment.course_id == course.id
            ).all()
        ]

        assessment_count = len(assessment_ids)

        submissions = db.query(Submission).filter(
            Submission.assessment_id.in_(assessment_ids),
            Submission.status == "submitted"
        ).all() if assessment_ids else []

        released_results = (
            db.query(Result)
            .join(Submission, Result.submission_id == Submission.id)
            .join(Assessment, Submission.assessment_id == Assessment.id)
            .filter(
                Assessment.course_id == course.id,
                Assessment.results_released == True,
                Submission.status == "submitted"
            )
            .all()
        )

        total_results = len(released_results)

        passed_count = sum(
            1 for result in released_results if result.passed
        )

        failed_count = total_results - passed_count

        average_percentage = (
            round(
                sum(result.percentage for result in released_results)
                / total_results,
                2
            )
            if total_results else 0
        )

        course_analytics.append({
            "course_id": course.id,
            "course_title": course.title,
            "total_students": enrollment_count,
            "total_assessments": assessment_count,
            "total_submissions": len(submissions),
            "released_results": total_results,
            "passed": passed_count,
            "failed": failed_count,
            "average_percentage": average_percentage
        })

    return {
        "instructor_name": current_user.full_name,
        "total_courses": len(courses),
        "courses": course_analytics
    }


# 3. COURSE TOPIC-WISE PERFORMANCE
@router.get("/courses/{course_id}/performance")
def course_performance(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == course_id,
        Course.instructor_id == current_user.id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found or access denied"
        )

    rows = (
        db.query(
            Question.topic,
            Response.is_correct,
            Question.marks
        )
        .join(
            Assessment,
            Question.assessment_id == Assessment.id
        )
        .join(
            Response,
            Response.question_id == Question.id
        )
        .join(
            Submission,
            Submission.id == Response.submission_id
        )
        .filter(
            Assessment.course_id == course_id,
            Assessment.results_released == True,
            Submission.status == "submitted",
            Question.topic.isnot(None)
        )
        .all()
    )

    topic_scores = {}

    for topic, is_correct, marks in rows:

        if topic not in topic_scores:
            topic_scores[topic] = {
                "earned_marks": 0,
                "total_marks": 0
            }

        topic_scores[topic]["total_marks"] += marks

        if is_correct:
            topic_scores[topic]["earned_marks"] += marks

    topic_performance = []

    for topic, scores in topic_scores.items():

        total_marks = scores["total_marks"]
        earned_marks = scores["earned_marks"]

        percentage = (
            round((earned_marks / total_marks) * 100, 2)
            if total_marks else 0
        )

        topic_performance.append({
            "topic": topic,
            "earned_marks": earned_marks,
            "total_marks": total_marks,
            "percentage": percentage,
            "needs_attention": percentage < 50
        })

    return {
        "course_id": course.id,
        "course_title": course.title,
        "topic_performance": topic_performance
    }
