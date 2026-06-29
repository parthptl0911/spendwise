"""
app/dependencies/auth.py

FastAPI dependency functions for authentication and role-based access control.

These dependencies are injected into route handlers via Depends(). They:
  1. Extract and validate the JWT access token.
  2. Load the authenticated user from the database.
  3. Enforce role requirements (MANAGER, ADMIN).

Role checks are done ONLY here — never duplicated in services or repositories.

Usage in a router:
    from app.dependencies.auth import get_current_user, require_manager

    @router.get("/expenses")
    async def list_expenses(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ):
        ...

    @router.get("/approvals")
    async def list_approvals(
        current_user: User = Depends(require_manager),
        db: AsyncSession = Depends(get_db),
    ):
        ...
"""
from __future__ import annotations

import uuid

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_token
from app.database.session import get_db
from app.exceptions.exceptions import ForbiddenException, UnauthorizedException
from app.models.user import User, UserRole
from app.repositories.user_repository import user_repository

# OAuth2 scheme — clients must send: Authorization: Bearer <access_token>
# tokenUrl points to the login endpoint for Swagger UI integration
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode the JWT access token and return the authenticated user.

    Flow:
      1. Extract the Bearer token via OAuth2PasswordBearer.
      2. Decode and verify the token signature and expiry.
      3. Load the user from the database by the `sub` claim.
      4. Verify the user account is active.

    Args:
        token: The raw JWT access token from the Authorization header.
        db:    The active async database session (injected via get_db).

    Returns:
        The authenticated User ORM instance.

    Raises:
        UnauthorizedException: If the token is invalid/expired, the user
            does not exist, or the user account is inactive.
    """
    # decode_token raises UnauthorizedException(INVALID_TOKEN) on failure
    payload = decode_token(token, settings)

    # Extract the user ID from the 'sub' claim
    user_id_str: str | None = payload.get("sub")
    if not user_id_str:
        raise UnauthorizedException(
            message="Token is missing required claims.",
            error_code="UNAUTHORIZED",
        )

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedException(
            message="Invalid token subject.",
            error_code="UNAUTHORIZED",
        )

    # Load user from DB
    user = await user_repository.get_by_id(db, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedException(
            message="User not found or account is inactive.",
            error_code="UNAUTHORIZED",
        )

    return user


async def require_manager(
    current_user: User = Depends(get_current_user),
) -> User:
    """Dependency that restricts access to MANAGER and ADMIN roles.

    MANAGER and ADMIN users are permitted; USER role is denied.

    Args:
        current_user: The authenticated user from get_current_user.

    Returns:
        The User instance if the role check passes.

    Raises:
        ForbiddenException: If the user's role is USER.
    """
    if current_user.role not in (UserRole.MANAGER, UserRole.ADMIN):
        raise ForbiddenException(
            message="This action requires Manager or Admin privileges."
        )
    return current_user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Dependency that restricts access to ADMIN role only.

    Args:
        current_user: The authenticated user from get_current_user.

    Returns:
        The User instance if the role check passes.

    Raises:
        ForbiddenException: If the user's role is not ADMIN.
    """
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenException(
            message="This action requires Admin privileges."
        )
    return current_user
