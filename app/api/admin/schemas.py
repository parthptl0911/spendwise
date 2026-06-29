"""
app/api/admin/schemas.py

Pydantic V2 schemas for admin invitation management.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.user import UserRole


class CreateInvitationRequest(BaseModel):
    """Request body for creating a user invitation (POST /admin/invitations).

    Attributes:
        email:              Email address to invite.
        temporary_username: Suggested username (user may change it).
        role:               Role to assign. Defaults to USER.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "newmember@example.com",
                "temporary_username": "new_member",
                "role": "USER",
            }
        }
    )

    email: EmailStr = Field(..., description="Email address to invite.")
    temporary_username: str = Field(
        ..., min_length=3, max_length=50, description="Suggested username."
    )
    role: UserRole = Field(default=UserRole.USER, description="Role to assign.")


class InvitationResponse(BaseModel):
    """Response after creating an invitation.

    Attributes:
        id:               Invitation UUID.
        invitation_link:  Full URL the invitee should follow.
        expires_at:       When the invitation expires (UTC).
        email:            The invited email address.
        temporary_username: Suggested username.
        role:             Assigned role.
        is_used:          Whether the invitation has been used.
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "invitation_link": "http://localhost:8000/auth/invitation/abc123token",
                "expires_at": "2024-01-18T10:30:00Z",
                "email": "newmember@example.com",
                "temporary_username": "new_member",
                "role": "USER",
                "is_used": False,
            }
        },
    )

    id: uuid.UUID
    invitation_link: str = Field(..., description="Full invitation URL to share.")
    expires_at: datetime
    email: str
    temporary_username: str
    role: UserRole
    is_used: bool


class InvitationValidateResponse(BaseModel):
    """Response for GET /auth/invitation/{token} — confirms invitation is valid.

    Attributes:
        email:              The email this invitation is for.
        temporary_username: Suggested username.
        role:               Role that will be assigned.
        expires_at:         When this invitation expires.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "newmember@example.com",
                "temporary_username": "new_member",
                "role": "USER",
                "expires_at": "2024-01-18T10:30:00Z",
            }
        }
    )

    email: str
    temporary_username: str
    role: UserRole
    expires_at: datetime


class CompleteRegistrationRequest(BaseModel):
    """Request body for POST /auth/complete-registration.

    Attributes:
        token:    The invitation token from the invitation link.
        username: Chosen username (may differ from temporary_username).
        password: Chosen password (min 8 characters).
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "token": "abc123securetoken",
                "username": "my_chosen_name",
                "password": "SecurePass123",
            }
        }
    )

    token: str = Field(..., description="Invitation token from the invitation link.")
    username: str = Field(
        ..., min_length=3, max_length=50, description="Chosen username."
    )
    password: str = Field(
        ..., min_length=8, description="Chosen password (min 8 characters)."
    )
