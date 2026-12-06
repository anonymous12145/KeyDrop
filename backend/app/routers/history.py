from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, require_admin
from app.models.sharing import AccessAttempt, Grant, Secret
from app.models.user import User
from app.responses import error_response, success_response
from app.schemas.sharing import AccessAttemptOut

router = APIRouter(tags=["history"])


@router.get("/secrets/{secret_id}/attempts")
def get_secret_attempts(
    secret_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = db.get(Secret, secret_id)
    if secret is None:
        return error_response("NOT_FOUND", "Secret not found", 404)
    if secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to view history for this secret", 403)

    rows = db.execute(
        select(AccessAttempt, User.email)
        .join(Grant, AccessAttempt.grant_id == Grant.id)
        .join(User, AccessAttempt.user_id == User.id)
        .where(Grant.secret_id == secret.id)
        .order_by(AccessAttempt.attempted_at.desc())
    ).all()

    data = []
    for attempt, user_email in rows:
        item = AccessAttemptOut.model_validate(attempt).model_dump()
        item["user_email"] = user_email
        data.append(item)
    return success_response(data)


@router.get("/admin/attempts")
def get_all_attempts(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.execute(
        select(AccessAttempt, User.email, Grant.secret_id)
        .join(User, AccessAttempt.user_id == User.id)
        .join(Grant, AccessAttempt.grant_id == Grant.id)
        .order_by(AccessAttempt.attempted_at.desc())
    ).all()

    data = []
    for attempt, user_email, secret_id in rows:
        item = AccessAttemptOut.model_validate(attempt).model_dump()
        item["user_email"] = user_email
        item["secret_id"] = secret_id
        data.append(item)
    return success_response(data)