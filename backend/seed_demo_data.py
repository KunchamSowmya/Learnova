"""Create repeatable fictional demo users and learning records.

Run from backend after configuring .env: python seed_demo_data.py
Demo password for all three accounts: LearnovaDemo!2026
Change these credentials before any public deployment.
"""
from datetime import datetime, timedelta

from app.database import Base, engine, SessionLocal
from app.models import (
    User, Course, Enrollment, Assessment, Question,
    Submission, Response, Result, Recommendation
)
from app.security import hash_password

Base.metadata.create_all(bind=engine)
DEMO_PASSWORD = "LearnovaDemo!2026"
ACCOUNTS = [
    ("Learnova Admin", "admin@learnova.demo", "admin"),
    ("Aarav Instructor", "instructor@learnova.demo", "instructor"),
    ("Ananya Student", "student@learnova.demo", "student"),
]

def main():
    db = SessionLocal()
    try:
        users = {}
        for name, email, role in ACCOUNTS:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(full_name=name, email=email,
                            password_hash=hash_password(DEMO_PASSWORD),
                            role=role, is_active=True)
                db.add(user)
                db.flush()
            users[role] = user

        instructor, student = users["instructor"], users["student"]
        course = db.query(Course).filter(
            Course.title == "Python Programming Fundamentals",
            Course.instructor_id == instructor.id
        ).first()
        if not course:
            course = Course(
                title="Python Programming Fundamentals",
                description="Core Python concepts, functions, collections and problem solving.",
                instructor_id=instructor.id
            )
            db.add(course)
            db.flush()

        enrollment = db.query(Enrollment).filter_by(
            student_id=student.id, course_id=course.id
        ).first()
        if not enrollment:
            db.add(Enrollment(student_id=student.id, course_id=course.id))

        assessment = db.query(Assessment).filter_by(
            course_id=course.id, title="Python Fundamentals Assessment"
        ).first()
        if not assessment:
            assessment = Assessment(
                course_id=course.id, created_by_id=instructor.id,
                title="Python Fundamentals Assessment", duration_minutes=20,
                passing_marks=3, total_marks=5, is_published=True,
                results_released=True
            )
            db.add(assessment)
            db.flush()
            question_data = [
                ("Variables", "Which keyword creates a function in Python?", ["func", "def", "function", "lambda"], "def", 1),
                ("Data types", "Which type stores True or False?", ["str", "int", "bool", "list"], "bool", 1),
                ("Loops", "Which loop iterates over a sequence?", ["for", "switch", "case", "goto"], "for", 1),
                ("Functions", "What does return do?", ["Prints text", "Ends a function and sends a value", "Starts a loop", "Imports a module"], "Ends a function and sends a value", 1),
                ("Lists", "Which method adds an item to the end of a list?", ["push()", "append()", "insertEnd()", "addLast()"], "append()", 1),
            ]
            for topic, prompt, options, answer, marks in question_data:
                db.add(Question(
                    assessment_id=assessment.id, topic=topic,
                    question_text=prompt, options=options,
                    correct_answer=answer,
                    explanation=f"The correct answer is {answer}.",
                    difficulty="easy", marks=marks,
                    approval_status="approved"
                ))
            db.flush()

        submission = db.query(Submission).filter_by(
            assessment_id=assessment.id, student_id=student.id
        ).first()
        if not submission:
            submission = Submission(
                assessment_id=assessment.id, student_id=student.id,
                started_at=datetime.utcnow() - timedelta(minutes=15),
                submitted_at=datetime.utcnow() - timedelta(minutes=5),
                status="submitted"
            )
            db.add(submission)
            db.flush()
            questions = db.query(Question).filter_by(assessment_id=assessment.id).order_by(Question.id).all()
            selected = [q.correct_answer if i < 3 else q.options[0] for i, q in enumerate(questions)]
            for question, answer in zip(questions, selected):
                db.add(Response(
                    submission_id=submission.id, question_id=question.id,
                    selected_answer=answer,
                    is_correct=(answer == question.correct_answer)
                ))
            db.add(Result(
                submission_id=submission.id, score=3, percentage=60,
                passed=True
            ))

        recommendation = db.query(Recommendation).filter_by(
            student_id=student.id, course_id=course.id, topic="Functions"
        ).first()
        if not recommendation:
            db.add(Recommendation(
                student_id=student.id, course_id=course.id,
                topic="Functions",
                message="Review function definitions, parameters and return values, then attempt the practice questions again.",
                is_read=False
            ))

        db.commit()
        print("Demo data is ready.")
        print("Admin: admin@learnova.demo")
        print("Instructor: instructor@learnova.demo")
        print("Student: student@learnova.demo")
        print(f"Password for all demo accounts: {DEMO_PASSWORD}")
        print("Change or remove demo credentials before public deployment.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
