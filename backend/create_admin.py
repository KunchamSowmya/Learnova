
from getpass import getpass

from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def create_admin():
    db = SessionLocal()

    try:
        name = input("Enter admin name: ").strip()
        email = input("Enter admin email: ").strip().lower()
        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")

        if len(name) < 2:
            print("Name must contain at least 2 characters.")
            return

        if len(password) < 8 or len(password) > 128:
            print("Password must contain 8 to 128 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            print("An account with this email already exists.")
            return

        admin = User(
            full_name=name,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully!")

    except Exception as error:
        db.rollback()
        print("Error creating admin:", error)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
