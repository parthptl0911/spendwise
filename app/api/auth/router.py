"""
app/api/auth/router.py

Authentication API router for SpendWise.

PUBLIC REGISTRATION IS REMOVED — SpendWise is invitation-only.
Use POST /admin/invitations to create an invitation, then:
  GET  /auth/invitation/{token}    — validate invitation
  POST /auth/complete-registration — complete registration with token

Endpoints:
  POST /auth/login                  — Authenticate and receive JWT tokens
  POST /auth/refresh                — Exchange a refresh token for new access token
  POST /auth/logout                 — Invalidate the current session
  GET  /auth/me                     — Retrieve the authenticated user's profile
  GET  /auth/invitation/{token}     — Validate an invitation token
  POST /auth/complete-registration  — Complete registration via invitation
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin.schemas import (
    CompleteRegistrationRequest,
    InvitationValidateResponse,
)
from app.api.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    TokenResponse,
    UserProfile,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.common import ErrorResponse, SuccessResponse
from app.services.auth_service import auth_service
from app.services.invitation_service import invitation_service

router = APIRouter()

@router.get(
    "/invitation/{token}",
    response_model=InvitationValidateResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate an invitation token",
    description=(
        "Validate the invitation token from the invitation link. "
        "Returns the pre-filled email and suggested username for the registration form. "
        "Raises 400 if the token is expired or already used."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Expired (INVITATION_EXPIRED) or used (INVITATION_ALREADY_USED)"},
        404: {"model": ErrorResponse, "description": "Token not found (INVITATION_NOT_FOUND)"},
    },
)
async def validate_invitation(
    token: str,
    db: AsyncSession = Depends(get_db),
) -> InvitationValidateResponse:
    """Validate an invitation token and return prefill data for the registration form."""
    return await invitation_service.validate_invitation(db, token)


@router.post(
    "/complete-registration",
    response_model=UserProfile,
    status_code=status.HTTP_201_CREATED,
    summary="Complete registration via invitation",
    description=(
        "Complete user registration using a valid invitation token. "
        "The user may choose their own username (different from the suggested one). "
        "The invitation is marked as used and cannot be reused."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Expired or already-used invitation"},
        404: {"model": ErrorResponse, "description": "Invitation not found"},
        409: {"model": ErrorResponse, "description": "Username already taken (USER_ALREADY_EXISTS)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def complete_registration(
    data: CompleteRegistrationRequest,
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    """Complete registration using a valid invitation token."""
    return await invitation_service.complete_registration(db, data)


# ---------------------------------------------------------------------------
# Standard auth endpoints (unchanged)
# ---------------------------------------------------------------------------

@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in and receive JWT tokens",
    description=(
        "Authenticate with username and password. On success, returns a short-lived "
        "access token and a long-lived refresh token. "
        "Every login attempt — success or failure — is recorded in the login history. "
        "Raises HTTP 401 if credentials are invalid or the account is inactive."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials (INVALID_CREDENTIALS)"},
    },
)
async def login(
    request: Request,
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate and return access + refresh tokens."""
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", "")
    device = "Mobile" if "Mobile" in user_agent else "Desktop"
    browser = user_agent.split("/")[0] if user_agent else "Unknown"

    return await auth_service.login(
        db,
        data,
        ip_address=ip_address,
        device=device,
        browser=browser,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description=(
        "Exchange a valid refresh token for a new short-lived access token. "
        "The refresh token itself is returned unchanged. "
        "Raises HTTP 401 if the refresh token is expired or invalid."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Invalid or expired refresh token (INVALID_TOKEN)"},
    },
)
async def refresh_token(data: RefreshRequest) -> TokenResponse:
    """Issue a new access token from a valid refresh token."""
    return await auth_service.refresh_token(data)


@router.post(
    "/logout",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out",
    description=(
        "Invalidate the current session. In the stateless JWT model, the client "
        "is responsible for discarding the tokens."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated (UNAUTHORIZED)"},
    },
)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """Log out the currently authenticated user."""
    await auth_service.logout(db, current_user)
    return SuccessResponse(message="Successfully logged out.")


@router.get(
    "/me",
    response_model=UserProfile,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description=(
        "Retrieve the public profile of the currently authenticated user. "
        "The password hash is never included in the response."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated (UNAUTHORIZED)"},
    },
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserProfile:
    """Return the authenticated user's public profile."""
    return await auth_service.get_me(current_user)
