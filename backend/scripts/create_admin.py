import getpass

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import sharing, user  # noqa: F401
from app.models.user import User
from app.security import hash_password, password_too_long


def main():
    Base.metadata.create_all(bind=engine)

    name = input("Admin name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass.getpass("Admin password: ")
    confirm = getpass.getpass("Confirm password: ")

    if not name or "@" not in email:
        print("Name and a valid email are required.")
        return
    if password != confirm:
        print("Passwords do not match.")
        return
    if len(password) < 8 or password_too_long(password):
        print("Password must be 8 characters and at most 72 bytes.")
        return

    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            print("A user with that email already exists.")
            return
        db.add(
            User(
                name=name,
                email=email,
                password_hash=hash_password(password),
                role="admin",
            )
        )
        db.commit()
    print(f"Admin {email} created.")


if __name__ == "__main__":
    main()