import hashlib
import secrets

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.db.session import get_db


def hash_token(raw_token: str) -> str:
    """Hash a bearer token for storage/lookup (never store the raw token)."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def issue_token(session: Session, email: str, full_name: str | None = None) -> tuple[models.User, str]:
    """Get-or-create a user by email and (re)issue a fresh bearer token.

    Returns the user and the raw token, which is shown to the caller exactly
    once — only its hash is persisted.
    """
    email = (email or "").strip().lower()
    if not email:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="email is required")

    user = session.scalar(select(models.User).where(models.User.email == email))
    if not user:
        user = models.User(email=email, full_name=full_name or email.split("@")[0])
        session.add(user)
        session.flush()

    raw_token = secrets.token_urlsafe(32)
    user.token_hash = hash_token(raw_token)
    session.commit()
    return user, raw_token


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> models.User:
    """Resolve the authenticated user from an `Authorization: Bearer <token>` header.

    Identity is derived server-side from the token — never from a client-supplied
    user_id — so a caller cannot access another workspace by guessing an id.
    """
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not authorization or not authorization.lower().startswith("bearer "):
        raise unauthorized

    raw_token = authorization.split(" ", 1)[1].strip()
    if not raw_token:
        raise unauthorized

    user = db.scalar(select(models.User).where(models.User.token_hash == hash_token(raw_token)))
    if not user:
        raise unauthorized
    return user
