from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# --- Secrets ---
class SecretCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    secret: str = Field(min_length=1, max_length=1000)


class SecretUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    secret: str | None = Field(default=None, min_length=1, max_length=1000)


class SecretSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    title: str
    created_at: datetime
    deleted_at: datetime | None = None


class SecretDetailOut(SecretSummaryOut):
    secret: str


# --- Grants ---
class GrantCreate(BaseModel):
    recipient_email: EmailStr
    expires_at: datetime
    max_views: int = Field(ge=1)

    @field_validator("expires_at")
    @classmethod
    def require_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.tzinfo.utcoffset(v) is None:
            raise ValueError("expires_at must include a timezone offset")
        return v


class GrantRevoke(BaseModel):
    revoked: Literal[True]


class GrantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    secret_id: int
    recipient_id: int
    expires_at: datetime
    max_views: int
    views_used: int
    revoked_at: datetime | None = None
    created_at: datetime


# --- Access Attempts ---
class AccessAttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    grant_id: int
    user_id: int
    client_ip: str
    allowed: bool
    reason: str
    attempted_at: datetime