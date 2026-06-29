"""
app/api/auth/schemas.py

Pydantic V2 request and response schemas for the SpendWise authentication module.

Schemas:
  RegisterRequest    — Body for POST /auth/register
  LoginRequest       — Body for POST /auth/login
  TokenResponse      — Response for /auth/login and /auth/refresh
  RefreshRequest     — Body for POST /auth/refresh
  UserProfile        — Response for GET /auth/me and POST /auth/register
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class RegisterRequest(BaseModel):
    """Request body for user registration (POST /auth/register).

    Attributes:
        username: Unique display name, 3–50 characters.
        email:    Valid email address; must be unique in the system.
        password: Plaintext password; minimum 8 characters.
                  Stored as a bcrypt hash — never in plaintext.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "john_doe",
                "email": "john@example.com",
                "password": "SecurePass123",
            }
        }
    )

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Unique username for login and display.",
    )
    email: EmailStr = Field(..., description="Valid email address.")
    password: str = Field(
        ...,
        min_length=8,
        description="Plaintext password (min 8 characters). Stored as bcrypt hash.",
    )


class LoginRequest(BaseModel):
    """Request body for user login (POST /auth/login).

    Attributes:
        username: Registered username.
        password: Plaintext password to verify against the stored hash.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "john_doe",
                "password": "SecurePass123",
            }
        }
    )

    username: str = Field(..., description="Registered username.")
    password: str = Field(..., description="User's plaintext password.")


class TokenResponse(BaseModel):
    """Response returned after a successful login or token refresh.

    Attributes:
        access_token:  Short-lived JWT for authenticating API requests.
        refresh_token: Long-lived JWT used to obtain new access tokens.
        token_type:    Always "bearer".
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    )

    access_token: str = Field(..., description="JWT access token.")
    refresh_token: str = Field(..., description="JWT refresh token.")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer').")


class RefreshRequest(BaseModel):
    """Request body for refreshing an access token (POST /auth/refresh).

    Attributes:
        refresh_token: The long-lived refresh token issued at login.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            }
        }
    )

    refresh_token: str = Field(..., description="Long-lived JWT refresh token.")


class UserProfile(BaseModel):
    """Public profile of an authenticated user. Never includes password_hash.

    Returned by:
      - POST /auth/register (newly created user)
      - GET  /auth/me       (currently authenticated user)

    Attributes:
        id:         User UUID.
        username:   Display name.
        email:      Email address.
        role:       UserRole enum value.
        is_active:  Whether the account is active.
        created_at: Account creation timestamp.
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "username": "john_doe",
                "email": "john@example.com",
                "role": "USER",
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID = Field(..., description="User's unique identifier.")
    username: str = Field(..., description="Username.")
    email: str = Field(..., description="Email address.")
    role: UserRole = Field(..., description="User role (USER, MANAGER, or ADMIN).")
    is_active: bool = Field(..., description="Whether the account is active.")
    created_at: datetime = Field(..., description="Account creation timestamp (UTC).")
