
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    User,
    Recommendation,
    Submission,
    Response,
    Question,
    Assessment,
    Material
)
from app.security import require_role

router = APIRouter(
    prefix="/student/recommendations",
    tags=["Student Recommendations"]
)


# 1. GENERATE PERSONALIZED RECOMMENDATIONS
@router.post("/generate")
def generate_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    rows = (
        db.query(
            Question.topic,
            Assessment.course_id,
            Response.is_correct,
            Question.marks
        )
        .join(Response, Response.question_id == Question.id)
        .join(Submission, Submission.id == Response.submission_id)
        .join(Assessment, Assessment.id == Submission.assessment_id)
        .filter(
            Submission.student_id == current_user.id,
            Submission.status == "submitted",
            Assessment.results_released.is_(True),
            Question.topic.isnot(None)
        )
        .all()
    )

    # Group scores separately for each course and topic
    topic_scores = {}

    for topic, course_id, is_correct, marks in rows:
        if not topic or not topic.strip():
            continue

        topic = topic.strip()
        key = (course_id, topic)

        if key not in topic_scores:
            topic_scores[key] = {
                "earned": 0,
                "total": 0
            }

        topic_scores[key]["total"] += marks or 0

        if is_correct:
            topic_scores[key]["earned"] += marks or 0

    created_recommendations = []
    updated_recommendations = []

    for (course_id, topic), data in topic_scores.items():

        total = data["total"]
        earned = data["earned"]

        if total <= 0:
            continue

        percentage = (earned / total) * 100

        # Recommend resources when performance is below 50%
        if percentage >= 50:
            continue

        # Find uploaded materials whose titles match this topic
        materials = db.query(Material).filter(
            Material.course_id == course_id,
            Material.title.ilike(f"%{topic}%")
        ).all()

        if materials:
            resource_details = "\n".join(
                [
                    f"- {material.title}: "
                    f"/materials/{material.id}/download"
                    for material in materials
                ]
            )

            message = (
                f"Your performance in {topic} is "
                f"{percentage:.2f}%, which is below 50%.\n\n"
                f"Recommended learning materials:\n"
                f"{resource_details}\n\n"
                f"Study these materials and practice more questions."
            )
        else:
            message = (
                f"Your performance in {topic} is "
                f"{percentage:.2f}%, which is below 50%.\n\n"
                f"No uploaded material with a matching topic title "
                f"was found in this course. Please contact your "
                f"instructor for suitable learning resources."
            )

        # Prevent duplicate recommendations for the same course/topic
        existing = db.query(Recommendation).filter(
            Recommendation.student_id == current_user.id,
            Recommendation.course_id == course_id,
            Recommendation.topic == topic
        ).first()

        if existing:
            # Refresh an existing recommendation with updated performance/resources
            existing.message = message
            existing.is_read = False
            updated_recommendations.append(topic)
        else:
            recommendation = Recommendation(
                student_id=current_user.id,
                course_id=course_id,
                topic=topic,
                message=message
            )

            db.add(recommendation)
            created_recommendations.append(topic)

    db.commit()

    return {
        "message": "Recommendations generated successfully",
        "recommendations_created": created_recommendations,
        "recommendations_updated": updated_recommendations,
        "total_created": len(created_recommendations),
        "total_updated": len(updated_recommendations)
    }


# 2. VIEW STUDENT RECOMMENDATIONS
@router.get("/")
def get_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    recommendations = db.query(Recommendation).filter(
        Recommendation.student_id == current_user.id
    ).order_by(
        Recommendation.created_at.desc()
    ).all()

    return {
        "total_recommendations": len(recommendations),
        "recommendations": [
            {
                "id": item.id,
                "course_id": item.course_id,
                "topic": item.topic,
                "message": item.message,
                "is_read": item.is_read,
                "created_at": item.created_at
            }
            for item in recommendations
        ]
    }


# 3. MARK RECOMMENDATION AS READ
@router.patch("/{recommendation_id}/read")
def mark_recommendation_read(
    recommendation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    recommendation = db.query(Recommendation).filter(
        Recommendation.id == recommendation_id,
        Recommendation.student_id == current_user.id
    ).first()

    if not recommendation:
        raise HTTPException(
            status_code=404,
            detail="Recommendation not found"
        )

    recommendation.is_read = True
    db.commit()

    return {
        "message": "Recommendation marked as read"
    }
