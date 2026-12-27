
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models import (
    User,
    Course,
    Enrollment,
    Material,
    Assessment,
    Recommendation
)
from app.schemas import CourseCreate, CourseUpdate, CourseResponse
from app.security import require_role, get_current_user


router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


# --------------------------------------------------
# HELPER: SEARCH COURSES
# --------------------------------------------------

def search_courses(query, search):
    if search and search.strip():
        keyword = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Course.title.ilike(keyword),
                Course.description.ilike(keyword)
            )
        )

    return query


# --------------------------------------------------
# 1. CREATE COURSE (INSTRUCTOR OR ADMIN)
# --------------------------------------------------

@router.post("/", response_model=CourseResponse, status_code=201)
def create_course(
    course_data: CourseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["instructor", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    course = Course(
        title=course_data.title,
        description=course_data.description,
        instructor_id=current_user.id
    )

    db.add(course)
    db.commit()
    db.refresh(course)

    return course


# --------------------------------------------------
# 2. ASSIGN / REASSIGN INSTRUCTOR (ADMIN ONLY)
# --------------------------------------------------

@router.patch("/{course_id}/assign-instructor",
              response_model=CourseResponse)
def assign_instructor(
    course_id: int,
    instructor_id: int = Body(..., embed=True),
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    # Check whether course exists
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    # Check whether selected user exists
    instructor = db.query(User).filter(
        User.id == instructor_id
    ).first()

    if not instructor:
        raise HTTPException(
            status_code=404,
            detail="Instructor not found"
        )

    # Verify selected user's role
    if instructor.role != "instructor":
        raise HTTPException(
            status_code=400,
            detail="Selected user is not an instructor"
        )

    # Only active instructors can be assigned
    if not instructor.is_active:
        raise HTTPException(
            status_code=400,
            detail="Cannot assign an inactive instructor"
        )

    # Assign or reassign instructor
    previous_instructor_id = course.instructor_id

    course.instructor_id = instructor.id

    db.commit()
    db.refresh(course)

    return course


# --------------------------------------------------
# 3. VIEW MY COURSES (INSTRUCTOR)
# --------------------------------------------------

@router.get("/my-courses", response_model=list[CourseResponse])
def get_my_courses(
    search: str = Query(None, min_length=1, max_length=100),
    current_user: User = Depends(require_role("instructor")),
    db: Session = Depends(get_db)
):
    query = db.query(Course).filter(
        Course.instructor_id == current_user.id
    )

    query = search_courses(query, search)

    return query.all()


# --------------------------------------------------
# 4. VIEW ENROLLED COURSES (STUDENT)
# --------------------------------------------------

@router.get("/enrolled", response_model=list[CourseResponse])
def get_enrolled_courses(
    search: str = Query(None, min_length=1, max_length=100),
    current_user: User = Depends(require_role("student")),
    db: Session = Depends(get_db)
):
    query = (
        db.query(Course)
        .join(Enrollment, Enrollment.course_id == Course.id)
        .filter(Enrollment.student_id == current_user.id)
    )

    query = search_courses(query, search)

    return query.all()


# --------------------------------------------------
# 5. VIEW ALL COURSES (ADMIN)
# --------------------------------------------------

@router.get("/", response_model=list[CourseResponse])
def get_all_courses(
    search: str = Query(None, min_length=1, max_length=100),
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db)
):
    query = db.query(Course)

    query = search_courses(query, search)

    return query.all()


# --------------------------------------------------
# 6. VIEW AVAILABLE COURSES (STUDENT)
# --------------------------------------------------

@router.get("/available", response_model=list[CourseResponse])
def get_available_courses(
    search: str = Query(None, min_length=1, max_length=100),
    current_user: User = Depends(require_role("student")),
    db: Session = Depends(get_db)
):
    enrolled_course_ids = db.query(
        Enrollment.course_id
    ).filter(
        Enrollment.student_id == current_user.id
    ).subquery()

    query = db.query(Course).filter(
        ~Course.id.in_(enrolled_course_ids)
    )

    query = search_courses(query, search)

    return query.all()


# --------------------------------------------------
# 7. UPDATE COURSE (OWNER INSTRUCTOR OR ADMIN)
# --------------------------------------------------

@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    course_data: CourseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["instructor", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if (
        current_user.role == "instructor"
        and course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only update your own courses"
        )

    course.title = course_data.title
    course.description = course_data.description

    db.commit()
    db.refresh(course)

    return course


# --------------------------------------------------
# 8. DELETE COURSE (OWNER INSTRUCTOR OR ADMIN)
# --------------------------------------------------

@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["instructor", "admin"]:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if (
        current_user.role == "instructor"
        and course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own courses"
        )

    enrollment_count = db.query(Enrollment).filter(
        Enrollment.course_id == course_id
    ).count()

    material_count = db.query(Material).filter(
        Material.course_id == course_id
    ).count()

    assessment_count = db.query(Assessment).filter(
        Assessment.course_id == course_id
    ).count()

    recommendation_count = db.query(Recommendation).filter(
        Recommendation.course_id == course_id
    ).count()

    if (
        enrollment_count > 0
        or material_count > 0
        or assessment_count > 0
        or recommendation_count > 0
    ):
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Course cannot be deleted because related records exist.",
                "enrollments": enrollment_count,
                "materials": material_count,
                "assessments": assessment_count,
                "recommendations": recommendation_count
            }
        )

    db.delete(course)
    db.commit()

    return {
        "message": "Course deleted successfully",
        "course_id": course_id
    }


# --------------------------------------------------
# 9. ENROLL IN COURSE (STUDENT)
# --------------------------------------------------

@router.post("/{course_id}/enroll")
def enroll_in_course(
    course_id: int,
    current_user: User = Depends(require_role("student")),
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

    existing_enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == course_id
    ).first()

    if existing_enrollment:
        raise HTTPException(
            status_code=409,
            detail="You are already enrolled in this course"
        )

    enrollment = Enrollment(
        student_id=current_user.id,
        course_id=course_id
    )

    try:
        db.add(enrollment)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Enrollment could not be completed"
        )

    return {
        "message": "Successfully enrolled in the course!",
        "course_id": course.id,
        "course_title": course.title,
        "student_id": current_user.id
    }
