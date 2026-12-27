
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.database import get_db
from app.models import (
    User,
    Course,
    Assessment,
    Submission,
    Result
)
from app.schemas import (
    AdminUserCreate,
    AdminUserUpdate,
    AdminUserResponse
)
from app.security import require_role, hash_password

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


# 1. ADMIN DASHBOARD
@router.get("/dashboard")
def admin_dashboard(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    total_students = db.query(User).filter(
        User.role == "student"
    ).count()

    total_instructors = db.query(User).filter(
        User.role == "instructor"
    ).count()

    return {
        "message": "Welcome to Learnova AI Admin Dashboard!",
        "admin_name": current_user.full_name,
        "total_students": total_students,
        "total_instructors": total_instructors
    }


# 2. VIEW ALL USERS
@router.get("/users", response_model=list[AdminUserResponse])
def get_all_users(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    return db.query(User).order_by(User.id.desc()).all()


# 3. CREATE STUDENT OR INSTRUCTOR
@router.post(
    "/users",
    response_model=AdminUserResponse,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    user_data: AdminUserCreate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    email = str(user_data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    new_user = User(
        full_name=user_data.full_name,
        email=email,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


# 4. VIEW USER BY ID
@router.get("/users/{user_id}", response_model=AdminUserResponse)
def get_user(
    user_id: int,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


# 5. UPDATE USER DETAILS
@router.put("/users/{user_id}", response_model=AdminUserResponse)
def update_user(
    user_id: int,
    user_data: AdminUserUpdate,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    email = str(user_data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email,
        User.id != user_id
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email is already registered"
        )

    user.full_name = user_data.full_name
    user.email = email

    db.commit()
    db.refresh(user)

    return user


# 6. ACTIVATE OR DEACTIVATE USER
@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    is_active: bool,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account"
        )

    user.is_active = is_active

    db.commit()

    return {
        "message": "User status updated successfully",
        "user_id": user.id,
        "is_active": user.is_active
    }

# 7. ADMIN PLATFORM-WIDE ANALYTICS
@router.get("/analytics")
def admin_analytics(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    total_students = db.query(User).filter(
        User.role == "student"
    ).count()

    total_instructors = db.query(User).filter(
        User.role == "instructor"
    ).count()

    total_courses = db.query(Course).count()

    total_assessments = db.query(Assessment).count()

    total_submissions = db.query(Submission).filter(
        Submission.status == "submitted"
    ).count()

    released_results = (
        db.query(Result)
        .join(Submission, Result.submission_id == Submission.id)
        .join(Assessment, Submission.assessment_id == Assessment.id)
        .filter(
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
        if total_results > 0 else 0
    )

    return {
        "total_students": total_students,
        "total_instructors": total_instructors,
        "total_courses": total_courses,
        "total_assessments": total_assessments,
        "total_submissions": total_submissions,
        "total_released_results": total_results,
        "passed": passed_count,
        "failed": failed_count,
        "average_percentage": average_percentage
    }


# 8. PLATFORM-WIDE ASSESSMENT MONITORING
@router.get("/assessments")
def get_all_assessments(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    """Return all assessments with course, instructor and attempt statistics."""
    if limit < 1 or limit > 100 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination values")

    attempt_counts = (
        db.query(
            Submission.assessment_id.label("assessment_id"),
            func.count(Submission.id).label("total_submissions"),
            func.sum(case((Submission.status == "submitted", 1), else_=0)).label("submitted_count"),
            func.sum(case((Submission.status == "in_progress", 1), else_=0)).label("in_progress_count"),
            func.sum(case((Submission.status == "expired", 1), else_=0)).label("expired_count")
        )
        .group_by(Submission.assessment_id)
        .subquery()
    )

    total = db.query(Assessment).count()
    rows = (
        db.query(Assessment, Course.title, User.full_name,
                 attempt_counts.c.total_submissions,
                 attempt_counts.c.submitted_count,
                 attempt_counts.c.in_progress_count,
                 attempt_counts.c.expired_count)
        .join(Course, Assessment.course_id == Course.id)
        .join(User, Course.instructor_id == User.id)
        .outerjoin(attempt_counts, attempt_counts.c.assessment_id == Assessment.id)
        .order_by(Assessment.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = []
    for assessment, course_title, instructor_name, total_submissions, submitted_count, in_progress_count, expired_count in rows:
        items.append({
            "assessment_id": assessment.id,
            "assessment_title": assessment.title,
            "course_id": assessment.course_id,
            "course_title": course_title,
            "instructor_name": instructor_name,
            "duration_minutes": assessment.duration_minutes,
            "total_marks": assessment.total_marks,
            "passing_marks": assessment.passing_marks,
            "is_published": assessment.is_published,
            "results_released": assessment.results_released,
            "total_submissions": total_submissions or 0,
            "submitted_count": submitted_count or 0,
            "in_progress_count": in_progress_count or 0,
            "expired_count": expired_count or 0,
            "created_at": assessment.created_at
        })

    return {"total_assessments": total, "limit": limit, "offset": offset, "assessments": items}
