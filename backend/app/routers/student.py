
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.database import get_db
from app.models import (
    User,
    Submission,
    Result,
    Response,
    Question,
    Assessment
)
from app.security import require_role

router = APIRouter(
    prefix="/student",
    tags=["Student"]
)


# 1. STUDENT DASHBOARD
@router.get("/dashboard")
def student_dashboard(
    current_user: User = Depends(require_role("student"))
):
    return {
        "message": "Welcome to your student dashboard!",
        "student_name": current_user.full_name,
        "student_email": current_user.email,
        "role": current_user.role
    }


# 2. STUDENT PERFORMANCE ANALYTICS
@router.get("/performance")
def student_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    results = (
        db.query(Result, Assessment)
        .join(
            Submission,
            Result.submission_id == Submission.id
        )
        .join(
            Assessment,
            Submission.assessment_id == Assessment.id
        )
        .filter(
            Submission.student_id == current_user.id,
            Submission.status == "submitted",
            Assessment.results_released == True
        )
        .all()
    )

    total_attempted = len(results)

    passed_count = sum(
        1 for result, assessment in results
        if result.passed
    )

    failed_count = total_attempted - passed_count

    average_percentage = (
        round(
            sum(result.percentage for result, assessment in results)
            / total_attempted,
            2
        )
        if total_attempted > 0 else 0
    )

    return {
        "student_name": current_user.full_name,
        "total_assessments_attempted": total_attempted,
        "passed": passed_count,
        "failed": failed_count,
        "average_percentage": average_percentage
    }


# 3. TOPIC-WISE PERFORMANCE
@router.get("/topic-performance")
def topic_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    rows = (
        db.query(
            Question.topic,
            func.sum(
                case(
                    (
                        Response.is_correct == True,
                        Question.marks
                    ),
                    else_=0
                )
            ).label("earned_marks"),
            func.sum(Question.marks).label("total_marks")
        )
        .join(
            Response,
            Response.question_id == Question.id
        )
        .join(
            Submission,
            Submission.id == Response.submission_id
        )
        .join(
            Assessment,
            Assessment.id == Question.assessment_id
        )
        .filter(
            Submission.student_id == current_user.id,
            Submission.status == "submitted",
            Assessment.results_released == True,
            Question.topic.isnot(None)
        )
        .group_by(Question.topic)
        .all()
    )

    topics = []

    for topic, earned_marks, total_marks in rows:

        percentage = (
            round((earned_marks / total_marks) * 100, 2)
            if total_marks else 0
        )

        topics.append({
            "topic": topic,
            "earned_marks": earned_marks,
            "total_marks": total_marks,
            "percentage": percentage,
            "needs_improvement": percentage < 50
        })

    return {
        "student_name": current_user.full_name,
        "topic_performance": topics
    }
