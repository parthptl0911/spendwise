"""
app/core/security.py
--------------------
Password hashing and JWT utility functions for the SpendWise backend.

Provides:
  - bcrypt-based password hashing and verification via passlib CryptContext
  - JWT access token creation (short-lived, carries sub + role + type claims)
  - JWT refresh token creation (long-lived, carries sub + type claims)
  - JWT decoding and verification with structured error handling

All token operations use HS256 algorithm via python-jose and
datetime.now(timezone.utc) for fully timezone-aware expiry timestamps.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import Settings

from app.exceptions.exceptions import UnauthorizedException


# ---------------------------------------------------------------------------
# Password hashing context
# ---------------------------------------------------------------------------

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    Args:
        password: The plaintext password string to hash.

    Returns:
        A bcrypt-hashed string suitable for storage in the database.
    """
    return _pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash.

    Args:
        plain:   The plaintext password provided by the user at login.
        hashed:  The bcrypt hash stored in the database for that user.

    Returns:
        True if the plaintext password matches the hash, False otherwise.
    """
    return _pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# JWT utilities
# ---------------------------------------------------------------------------

_ALGORITHM = "HS256"


def create_access_token(subject: str, role: str, settings: Settings) -> str:
    """Create a short-lived JWT access token.

    The token payload includes:
      - ``sub``  : the subject (typically the user's UUID as a string)
      - ``role`` : the user's role (USER, MANAGER, or ADMIN)
      - ``type`` : always ``"access"`` to distinguish from refresh tokens
      - ``exp``  : expiry timestamp derived from ``ACCESS_TOKEN_EXPIRE_MINUTES``

    Args:
        subject:  The unique identifier of the authenticated user (UUID string).
        role:     The user's role string (e.g. ``"USER"``, ``"MANAGER"``, ``"ADMIN"``).
        settings: The application ``Settings`` instance that supplies ``SECRET_KEY``
                  and ``ACCESS_TOKEN_EXPIRE_MINUTES``.

    Returns:
        A signed JWT string that the client should include as a Bearer token.
    """
    expire: datetime = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=_ALGORITHM)


def create_refresh_token(subject: str, settings: Settings) -> str:
    """Create a long-lived JWT refresh token.

    The token payload includes:
      - ``sub``  : the subject (typically the user's UUID as a string)
      - ``type`` : always ``"refresh"`` to distinguish from access tokens
      - ``exp``  : expiry timestamp derived from ``REFRESH_TOKEN_EXPIRE_DAYS``

    Args:
        subject:  The unique identifier of the authenticated user (UUID string).
        settings: The application ``Settings`` instance that supplies ``SECRET_KEY``
                  and ``REFRESH_TOKEN_EXPIRE_DAYS``.

    Returns:
        A signed JWT string used to obtain new access tokens via ``/auth/refresh``.
    """
    expire: datetime = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=_ALGORITHM)


def decode_token(token: str, settings: Settings) -> dict[str, Any]:
    """Decode and verify a JWT token.

    Validates the token's signature and expiry using the application's
    ``SECRET_KEY``.  Any ``JWTError`` (expired, malformed, bad signature, etc.)
    is converted into an ``UnauthorizedException`` so callers receive a
    consistent, HTTP-mapped error rather than a raw jose exception.

    Args:
        token:    The raw JWT string (typically extracted from the Authorization
                  header by a FastAPI dependency).
        settings: The application ``Settings`` instance supplying ``SECRET_KEY``.

    Returns:
        The decoded payload as a plain ``dict``.

    Raises:
        UnauthorizedException: With ``error_code="INVALID_TOKEN"`` if the token
            is expired, has an invalid signature, or is otherwise malformed.
    """
    try:
        payload: dict[str, Any] = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[_ALGORITHM]
        )
        return payload
    except JWTError as exc:
        raise UnauthorizedException(
            message="Could not validate credentials.",
            error_code="INVALID_TOKEN",
        ) from exc
