"""
app/api/users/router.py

User management API router for SpendWise.

Admin endpoints (require ADMIN role):
  GET    /users           — List all users
  GET    /users/{id}      — Get a user by ID
  PUT    /users/{id}      — Update a user
  DELETE /users/{id}      — Delete a user

Self-service endpoints (any authenticated user):
  GET    /users/profile           — Get own profile
  PUT    /users/profile           — Update own profile (username, full_name, password)
  GET    /users/login-history     — View own login history
                                   (Admin can view all users' history)
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.users.schemas import (
    LoginHistoryResponse,
    ProfileResponse,
    ProfileUpdateRequest,
    UserResponse,
    UserUpdateRequest,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User, UserRole
from app.schemas.common import ErrorResponse, SuccessResponse
from app.services.user_service import user_service

router = APIRouter()


# ---------------------------------------------------------------------------
# Self-service profile endpoints (any authenticated user)
# ---------------------------------------------------------------------------

@router.get(
    "/profile",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get own profile",
    description="Retrieve the authenticated user's own profile.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def get_profile(
    current_user: User = Depends(get_current_user),
) -> ProfileResponse:
    """Return the current user's profile."""
    return ProfileResponse.model_validate(current_user)


@router.put(
    "/profile",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update own profile",
    description=(
        "Update the authenticated user's own profile. "
        "Editable fields: username, full_name, password. "
        "Email cannot be changed."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        409: {"model": ErrorResponse, "description": "Username already taken"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def update_profile(
    data: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfileResponse:
    """Update the current user's own profile."""
    user = await user_service.update_profile(db, current_user, data)
    return ProfileResponse.model_validate(user)


@router.get(
    "/login-history",
    response_model=list[LoginHistoryResponse],
    status_code=status.HTTP_200_OK,
    summary="View login history",
    description=(
        "View login history. "
        "Regular users see only their own history. "
        "Admins can view all users' login history."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def get_login_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[LoginHistoryResponse]:
    """Return login history for the current user (or all if Admin)."""
    records = await user_service.get_login_history(db, current_user)
    return [LoginHistoryResponse.model_validate(r) for r in records]


# ---------------------------------------------------------------------------
# Admin-only user management endpoints
# ---------------------------------------------------------------------------

@router.get(
    "",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="List all users (Admin)",
    description="Retrieve a list of all registered users. Requires ADMIN role.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
    },
)
async def list_users(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    """Return all users in the system."""
    users = await user_service.get_all(db)
    return [UserResponse.model_validate(u) for u in users]


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user by ID (Admin)",
    description="Retrieve a specific user by UUID. Requires ADMIN role.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
        404: {"model": ErrorResponse, "description": "User not found (NOT_FOUND)"},
    },
)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Return a single user by UUID."""
    user = await user_service.get_by_id(db, user_id)
    return UserResponse.model_validate(user)


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a user (Admin)",
    description="Update a user's fields. All fields optional. Requires ADMIN role.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
        404: {"model": ErrorResponse, "description": "User not found (NOT_FOUND)"},
    },
)
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdateRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Update a user's fields."""
    user = await user_service.update_user(db, user_id, data)
    return UserResponse.model_validate(user)


@router.delete(
    "/{user_id}",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a user (Admin)",
    description="Permanently delete a user account. Requires ADMIN role.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
        404: {"model": ErrorResponse, "description": "User not found (NOT_FOUND)"},
    },
)
async def delete_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """Permanently delete a user."""
    await user_service.delete_user(db, user_id)
    return SuccessResponse(message=f"User '{user_id}' has been deleted.")
