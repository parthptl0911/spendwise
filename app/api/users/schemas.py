"""
app/api/users/schemas.py

Pydantic V2 schemas for user management, profile, and login history endpoints.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.login_history import LoginStatus
from app.models.user import UserRole


class UserResponse(BaseModel):
    """Complete public profile of a user (Admin view). Never includes password_hash."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "username": "john_doe",
                "email": "john@example.com",
                "full_name": "John Doe",
                "role": "USER",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID
    username: str
    email: str
    full_name: str | None = None
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserUpdateRequest(BaseModel):
    """Request body for updating a user (Admin: PUT /users/{id}).

    Admin use only — all fields optional.
    """

    model_config = ConfigDict(
        json_schema_extra={"example": {"role": "MANAGER", "is_active": True}}
    )

    username: str | None = Field(default=None, min_length=3, max_length=50)
    email: EmailStr | None = None
    role: UserRole | None = None
    is_active: bool | None = None


class ProfileResponse(BaseModel):
    """User's own profile (GET /users/profile).

    Same as UserResponse but only for the current user.
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "username": "john_doe",
                "email": "john@example.com",
                "full_name": "John Doe",
                "role": "USER",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID
    username: str
    email: str
    full_name: str | None = None
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ProfileUpdateRequest(BaseModel):
    """Request body for updating own profile (PUT /users/profile).

    Email cannot be changed. Password change is optional.

    Attributes:
        username:  New username (optional).
        full_name: New full name (optional).
        password:  New password — if provided, min 8 characters (optional).
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "new_username",
                "full_name": "John A. Doe",
                "password": "NewSecurePass123",
            }
        }
    )

    username: str | None = Field(default=None, min_length=3, max_length=50)
    full_name: str | None = Field(default=None, max_length=255)
    password: str | None = Field(default=None, min_length=8)


class LoginHistoryResponse(BaseModel):
    """A single login history record returned by GET /users/login-history."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "user_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "login_time": "2024-01-15T10:30:00Z",
                "ip_address": "192.168.1.1",
                "device": "Desktop",
                "browser": "Mozilla",
                "status": "SUCCESS",
            }
        },
    )

    id: uuid.UUID
    user_id: uuid.UUID | None
    login_time: datetime
    ip_address: str | None
    device: str | None
    browser: str | None
    status: LoginStatus
