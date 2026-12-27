
from getpass import getpass

from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def reset_password():
    db = SessionLocal()

    try:
        # Get instructor email
        email = input("Enter instructor email: ").strip().lower()

        # Find instructor account
        instructor = db.query(User).filter(
            User.email == email,
            User.role == "instructor"
        ).first()

        if not instructor:
            print("Instructor account not found.")
            return

        # Get new password securely
        new_password = getpass("Enter new password: ")
        confirm_password = getpass("Confirm new password: ")

        # Validate password
        if len(new_password) < 8 or len(new_password) > 128:
            print("Password must be between 8 and 128 characters.")
            return

        if new_password != confirm_password:
            print("Passwords do not match.")
            return

        # Hash and update password
        instructor.password_hash = hash_password(new_password)

        db.commit()

        print("\nInstructor password reset successfully!")
        print("Instructor name:", instructor.full_name)
        print("Instructor email:", instructor.email)

    except Exception as error:
        db.rollback()
        print("Error resetting password:", error)

    finally:
        db.close()


if __name__ == "__main__":
    reset_password()
