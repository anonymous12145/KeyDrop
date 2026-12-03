from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import COOKIE_SECURE, JWT_EXPIRE_MINUTES
from app.db import get_db
from app.deps import COOKIE_NAME, get_current_user
from app.models.user import User
from app.responses import error_response, success_response
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.post("/register")
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        return error_response("EMAIL_TAKEN", "Email is already registered", 400)

    user = User(
        name=body.name,
        email=email,
        password_hash=hash_password(body.password),
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return success_response(user_to_dict(user), 201)


@router.post("/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if (
        user is None
        or not user.is_active
        or not verify_password(body.password, user.password_hash)
    ):
        return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)

    token = create_access_token(user.id, user.role)
    response = success_response(user_to_dict(user))
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        max_age=JWT_EXPIRE_MINUTES * 60,
    )
    return response


@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    response = success_response({"message": "Logged out"})
    response.delete_cookie(
        key=COOKIE_NAME, httponly=True, secure=COOKIE_SECURE, samesite="strict"
    )
    return response


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return success_response(user_to_dict(user))


@router.patch("/password")
def change_password(
    body: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(body.old_password, user.password_hash):
        return error_response("WRONG_PASSWORD", "Old password is incorrect", 401)
    user.password_hash = hash_password(body.new_password)
    db.commit()
    return success_response({"message": "Password changed"})