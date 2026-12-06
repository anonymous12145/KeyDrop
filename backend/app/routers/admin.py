from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import require_admin
from app.models.user import User
from app.responses import error_response, success_response

router = APIRouter(prefix="/admin", tags=["admin"])


class UserStatusUpdate(BaseModel):
    is_active: bool


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.get("/users")
def list_users(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).order_by(User.id)).all()
    return success_response([user_to_dict(u) for u in users])


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    body: UserStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin.id:
        return error_response("CANNOT_MODIFY_SELF", "You cannot change your own status", 403)

    user = db.get(User, user_id)
    if user is None:
        return error_response("NOT_FOUND", "User not found", 404)

    user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    return success_response(user_to_dict(user))