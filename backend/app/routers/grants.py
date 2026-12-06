from cryptography.fernet import InvalidToken
from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models.sharing import AccessAttempt, Grant, Secret
from app.models.user import User, utcnow
from app.responses import error_response, success_response
from app.routers.vault import decrypt_secret
from app.schemas.sharing import GrantCreate, GrantOut, GrantRevoke

router = APIRouter(tags=["grants"])


@router.post("/secrets/{secret_id}/grants")
def create_grant(
    secret_id: int,
    payload: GrantCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = db.get(Secret, secret_id)
    if secret is None or secret.deleted_at is not None:
        return error_response("NOT_FOUND", "Secret not found", 404)
    if secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to share this secret", 403)

    if payload.expires_at <= utcnow():
        return error_response("INVALID_INPUT", "expires_at must be in the future", 400)

    recipient = db.scalar(select(User).where(User.email == payload.recipient_email))
    if recipient is None or not recipient.is_active:
        return error_response("INVALID_INPUT", "Recipient user not found or inactive", 400)
    if recipient.id == user.id:
        return error_response("INVALID_INPUT", "Cannot share a secret with yourself", 400)

    grant = Grant(
        secret_id=secret.id,
        recipient_id=recipient.id,
        expires_at=payload.expires_at,
        max_views=payload.max_views,
    )
    db.add(grant)
    db.commit()
    db.refresh(grant)
    return success_response(GrantOut.model_validate(grant).model_dump(), status_code=201)


@router.get("/grants/received")
def list_received_grants(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.execute(
        select(Grant, Secret.title, User.email)
        .join(Secret, Grant.secret_id == Secret.id)
        .join(User, Secret.owner_id == User.id)
        .where(Grant.recipient_id == user.id)
        .order_by(Grant.created_at.desc())
    ).all()

    data = []
    for grant, secret_title, owner_email in rows:
        item = GrantOut.model_validate(grant).model_dump()
        item["secret_title"] = secret_title
        item["owner_email"] = owner_email
        data.append(item)
    return success_response(data)


@router.patch("/grants/{grant_id}")
def revoke_grant(
    grant_id: int,
    payload: GrantRevoke,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    grant = db.get(Grant, grant_id)
    if grant is None:
        return error_response("NOT_FOUND", "Grant not found", 404)

    secret = db.get(Secret, grant.secret_id)
    if secret is None or secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to revoke this grant", 403)

    if grant.revoked_at is None:
        grant.revoked_at = utcnow()
        db.commit()
        db.refresh(grant)

    data = GrantOut.model_validate(grant).model_dump()
    data["reminder"] = (
        "Revoking stops future reveals, but cannot erase an already copied password. "
        "Change the original password immediately."
    )
    return success_response(data)


@router.post("/grants/{grant_id}/reveal")
def reveal_grant(
    grant_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    grant = db.get(Grant, grant_id)
    if grant is None:
        return error_response("NOT_FOUND", "Grant not found", 404)

    client_ip = request.client.host if request.client else "unknown"

    result = db.execute(
        update(Grant)
        .where(
            Grant.id == grant_id,
            Grant.recipient_id == user.id,
            Grant.revoked_at.is_(None),
            Grant.expires_at > func.now(),
            Grant.views_used < Grant.max_views,
        )
        .values(views_used=Grant.views_used + 1)
    )
    allowed = result.rowcount == 1

    if not allowed:
        db.expire(grant)
        grant = db.get(Grant, grant_id)
        now = utcnow()

        if grant.recipient_id != user.id:
            code, msg = "NOT_RECIPIENT", "You are not the recipient of this grant"
        elif grant.revoked_at is not None:
            code, msg = "REVOKED", "Access was revoked"
        elif grant.expires_at <= now:
            code, msg = "EXPIRED", "Grant has expired"
        else:
            code, msg = "VIEW_LIMIT", "Maximum view limit reached"

        attempt = AccessAttempt(
            grant_id=grant.id,
            user_id=user.id,
            client_ip=client_ip,
            allowed=False,
            reason=code,
        )
        db.add(attempt)
        db.commit()
        return error_response(code, msg, 403)

    secret = db.get(Secret, grant.secret_id)
    if secret is None or secret.deleted_at is not None or not secret.secret_encrypted:
        db.rollback()
        return error_response("REVOKED", "Secret is no longer available", 403)

    try:
        plaintext = decrypt_secret(secret.secret_encrypted)
    except InvalidToken:
        db.rollback()
        return error_response("DECRYPT_ERROR", "Failed to decrypt secret", 500)

    attempt = AccessAttempt(
        grant_id=grant.id,
        user_id=user.id,
        client_ip=client_ip,
        allowed=True,
        reason="OK",
    )
    db.add(attempt)
    db.commit()

    response = success_response(
        {
            "grant_id": grant.id,
            "secret_id": secret.id,
            "title": secret.title,
            "secret": plaintext,
        }
    )
    response.headers["Cache-Control"] = "no-store"
    return response