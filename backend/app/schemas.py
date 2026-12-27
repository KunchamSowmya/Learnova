from datetime import datetime
from pydantic import BaseModel, EmailStr, Field
from typing import Literal, Optional


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student", "instructor"]


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class AdminUserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["student", "instructor"]


class AdminUserUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr


class AdminUserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = {"from_attributes": True}
class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: Optional[str] = None


class CourseUpdate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: Optional[str] = None


class CourseResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    instructor_id: int

    model_config = {"from_attributes": True}
# Create Assessment
class AssessmentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    duration_minutes: int = Field(gt=0, le=180)
    passing_marks: int = Field(gt=0)
    total_marks: int = Field(gt=0)


# Assessment Response
class AssessmentResponse(BaseModel):
    id: int
    course_id: int
    created_by_id: int
    title: str
    duration_minutes: int
    passing_marks: int
    total_marks: int
    is_published: bool
    results_released: bool

    model_config = {"from_attributes": True}


# Create MCQ Question
class QuestionCreate(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    question_text: str = Field(min_length=5)
    options: list[str] = Field(min_length=2, max_length=5)
    correct_answer: str
    explanation: Optional[str] = None
    difficulty: str = "medium"
    marks: int = Field(default=1, gt=0)


# Question Response for Instructor
class QuestionResponse(BaseModel):
    id: int
    assessment_id: int
    topic: str
    question_text: str
    options: list[str]
    correct_answer: str
    explanation: Optional[str]
    difficulty: str
    marks: int
    approval_status: str

    model_config = {"from_attributes": True}

class AnswerItem(BaseModel):
    question_id: int
    selected_answer: str = Field(min_length=1, max_length=500)


class AssessmentSubmit(BaseModel):
    answers: list[AnswerItem]
class AIQuestionGenerate(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    difficulty: str = "medium"
    number_of_questions: int = Field(default=5, ge=1, le=20)
class QuestionUpdate(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    question_text: str = Field(min_length=5)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_answer: str
    explanation: Optional[str] = None
    difficulty: Literal["easy", "medium", "hard"]
    marks: int = Field(default=1, gt=0)


class QuestionReview(BaseModel):
    approval_status: Literal["approved", "rejected"]