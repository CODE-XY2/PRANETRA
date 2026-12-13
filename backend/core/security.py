"""Password hashing, JWT HTTP-only cookie tokens, and unique CAREMESH ID generation."""

from __future__ import annotations

import secrets
import string
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from passlib.context import CryptContext

from backend.core.config import get_settings

pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")

_SAFE_ID_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def generate_caremesh_id(prefix: str = "CM") -> str:
    """Generate a non-Aadhaar, random human-readable CAREMESH ID like CM-7H4K9P."""
    token = "".join(secrets.choice(_SAFE_ID_ALPHABET) for _ in range(6))
    return f"{prefix}-{token}"


def generate_code(prefix: str, length: int = 5) -> str:
    chars = string.digits + "ABCDEFGHJKLMNPQRSTUVWXYZ"
    return f"{prefix}-{''.join(secrets.choice(chars) for _ in range(length))}"


def create_session_token(
    *,
    user_id: str,
    role: str,
    facility_id: Optional[str] = None,
    expires_hours: Optional[int] = None,
) -> str:
    settings = get_settings()
    ttl = expires_hours or settings.SESSION_EXPIRE_HOURS
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "role": role,
        "facility_id": facility_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def decode_session_token(token: str) -> Optional[dict[str, Any]]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
