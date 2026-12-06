from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import FERNET_KEY
from app.db import get_db
from app.deps import get_current_user
from app.models.sharing import Grant, Secret
from app.models.user import User, utcnow
from app.responses import error_response, success_response
from app.schemas.sharing import (
    SecretCreate,
    SecretDetailOut,
    SecretSummaryOut,
    SecretUpdate,
)

router = APIRouter(prefix="/secrets", tags=["secrets"])


def get_fernet() -> Fernet:
    key = FERNET_KEY.encode("utf-8") if isinstance(FERNET_KEY, str) else FERNET_KEY
    return Fernet(key)


def encrypt_secret(plaintext: str) -> str:
    return get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    return get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


@router.post("")
def create_secret(
    payload: SecretCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = Secret(
        owner_id=user.id,
        title=payload.title,
        secret_encrypted=encrypt_secret(payload.secret),
    )
    db.add(secret)
    db.commit()
    db.refresh(secret)
    return success_response(
        SecretSummaryOut.model_validate(secret).model_dump(), status_code=201
    )


@router.get("")
def list_secrets(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rows = db.scalars(
        select(Secret)
        .where(Secret.owner_id == user.id, Secret.deleted_at.is_(None))
        .order_by(Secret.created_at.desc())
    ).all()
    data = [SecretSummaryOut.model_validate(s).model_dump() for s in rows]
    return success_response(data)


@router.get("/{secret_id}")
def get_secret(
    secret_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = db.get(Secret, secret_id)
    if secret is None or secret.deleted_at is not None:
        return error_response("NOT_FOUND", "Secret not found", 404)
    if secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to access this secret", 403)
    if not secret.secret_encrypted:
        return error_response("NOT_FOUND", "Secret value unavailable", 404)

    try:
        plaintext = decrypt_secret(secret.secret_encrypted)
    except InvalidToken:
        return error_response("DECRYPT_ERROR", "Failed to decrypt secret", 500)

    out = SecretDetailOut(
        id=secret.id,
        owner_id=secret.owner_id,
        title=secret.title,
        created_at=secret.created_at,
        deleted_at=secret.deleted_at,
        secret=plaintext,
    )
    return success_response(out.model_dump())


@router.patch("/{secret_id}")
def update_secret(
    secret_id: int,
    payload: SecretUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = db.get(Secret, secret_id)
    if secret is None or secret.deleted_at is not None:
        return error_response("NOT_FOUND", "Secret not found", 404)
    if secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to modify this secret", 403)

    if payload.title is not None:
        secret.title = payload.title
    if payload.secret is not None:
        secret.secret_encrypted = encrypt_secret(payload.secret)

    db.commit()
    db.refresh(secret)
    return success_response(SecretSummaryOut.model_validate(secret).model_dump())


@router.delete("/{secret_id}")
def delete_secret(
    secret_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    secret = db.get(Secret, secret_id)
    if secret is None or secret.deleted_at is not None:
        return error_response("NOT_FOUND", "Secret not found", 404)
    if secret.owner_id != user.id:
        return error_response("FORBIDDEN", "Not allowed to delete this secret", 403)

    now = utcnow()
    secret.deleted_at = now
    secret.secret_encrypted = None

    db.execute(
        update(Grant)
        .where(Grant.secret_id == secret.id, Grant.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()
    return success_response({"id": secret.id, "deleted": True})