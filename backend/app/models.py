
from sqlalchemy import (
    Column, Integer, String, Boolean, ForeignKey,
    DateTime, Text, Float, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


# 1. USERS
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # admin, instructor, student
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    courses_taught = relationship("Course", back_populates="instructor")
    enrollments = relationship("Enrollment", back_populates="student")
    submissions = relationship("Submission", back_populates="student")
    recommendations = relationship("Recommendation", back_populates="student")


# 2. COURSES
class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    description = Column(Text)
    instructor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    instructor = relationship("User", back_populates="courses_taught")
    enrollments = relationship("Enrollment", back_populates="course")
    materials = relationship("Material", back_populates="course")
    assessments = relationship("Assessment", back_populates="course")


# 3. ENROLLMENTS
class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("student_id", "course_id"),
    )

    student = relationship("User", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


# 4. LEARNING MATERIALS
class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    file_url = Column(String(500))
    material_type = Column(String(50))
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    course = relationship("Course", back_populates="materials")
    uploaded_by = relationship("User")


# 5. ASSESSMENTS
class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    duration_minutes = Column(Integer, nullable=False)
    passing_marks = Column(Float, default=50.0)
    total_marks = Column(Float, default=0)
    is_published = Column(Boolean, default=False)
    results_released = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    course = relationship("Course", back_populates="assessments")
    created_by = relationship("User")
    questions = relationship("Question", back_populates="assessment")
    submissions = relationship("Submission", back_populates="assessment")


# 6. QUESTIONS
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    topic = Column(String(150))
    question_text = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    correct_answer = Column(String(255), nullable=False)
    explanation = Column(Text)
    difficulty = Column(String(20))
    marks = Column(Float, default=1)
    approval_status = Column(String(30), default="pending")

    assessment = relationship("Assessment", back_populates="questions")
    responses = relationship("Response", back_populates="question")


# 7. SUBMISSIONS
class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    submitted_at = Column(DateTime)
    status = Column(String(20), default="in_progress")

    __table_args__ = (
        UniqueConstraint("assessment_id", "student_id"),
    )

    assessment = relationship("Assessment", back_populates="submissions")
    student = relationship("User", back_populates="submissions")
    responses = relationship("Response", back_populates="submission")
    result = relationship("Result", back_populates="submission", uselist=False)


# 8. RESPONSES
class Response(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    selected_answer = Column(String(255))
    is_correct = Column(Boolean, default=False)

    __table_args__ = (
        UniqueConstraint("submission_id", "question_id"),
    )

    submission = relationship("Submission", back_populates="responses")
    question = relationship("Question", back_populates="responses")


# 9. RESULTS
class Result(Base):
    __tablename__ = "results"

    id = Column(Integer, primary_key=True, index=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), unique=True)
    score = Column(Float, default=0)
    percentage = Column(Float, default=0)
    passed = Column(Boolean, default=False)
    evaluated_at = Column(DateTime, default=datetime.utcnow)

    submission = relationship("Submission", back_populates="result")


# 10. RECOMMENDATIONS
class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    topic = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="recommendations")
    course = relationship("Course")
