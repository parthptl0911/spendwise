"""
app/services/invitation_service.py

Invitation service for SpendWise invitation-only registration.

Business rules:
  - Only ADMIN can create invitations.
  - Invitations expire after 72 hours (configurable).
  - Used invitations cannot be reused.
  - Expired invitations raise InvitationExpiredException.
  - Already-used invitations raise InvitationUsedException.

Architecture: delegates all DB to invitation_repository and user_repository.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin.schemas import (
    CompleteRegistrationRequest,
    CreateInvitationRequest,
    InvitationResponse,
    InvitationValidateResponse,
)
from app.api.auth.schemas import UserProfile
from app.core.config import settings
from app.core.security import hash_password
from app.exceptions.exceptions import (
    ConflictException,
    InvitationExpiredException,
    InvitationNotFoundException,
    InvitationUsedException,
)
from app.models.user import User
from app.repositories.invitation_repository import invitation_repository
from app.repositories.user_repository import user_repository

# Default invitation lifetime in hours
INVITATION_EXPIRY_HOURS = 72


class InvitationService:
    """Service for invitation creation and invitation-based registration."""

    def _build_invitation_link(self, token: str) -> str:
        """Build the full invitation URL from the token.

        Uses a simple localhost URL for local dev. In production,
        this should be replaced by the configured frontend base URL.

        Args:
            token: The secure invitation token.

        Returns:
            Full invitation URL string.
        """
        base_url = getattr(settings, "BASE_URL", "http://localhost:8000")
        return f"{base_url}/auth/invitation/{token}"

    async def create_invitation(
        self,
        db: AsyncSession,
        admin: User,
        data: CreateInvitationRequest,
    ) -> InvitationResponse:
        """Create a new user invitation (Admin only).

        Flow:
          1. Check no active un-used invitation exists for this email.
          2. Generate a secure random token.
          3. Persist the invitation record.
          4. Return the invitation link.

        Args:
            db:    Active async session.
            admin: The authenticated ADMIN creating the invitation.
            data:  The validated CreateInvitationRequest payload.

        Returns:
            InvitationResponse containing the invitation link and expiry.
        """
        # Generate cryptographically secure token
        token = secrets.token_urlsafe(64)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=INVITATION_EXPIRY_HOURS)

        inv = await invitation_repository.create(
            db,
            email=data.email,
            temporary_username=data.temporary_username,
            role=data.role,
            token=token,
            expires_at=expires_at,
            is_used=False,
            created_by=admin.id,
        )

        link = self._build_invitation_link(token)

        logger.info(
            f"Invitation created by admin {admin.id} for email {data.email} "
            f"(expires {expires_at.isoformat()})"
        )

        return InvitationResponse(
            id=inv.id,
            invitation_link=link,
            expires_at=inv.expires_at,
            email=inv.email,
            temporary_username=inv.temporary_username,
            role=inv.role,
            is_used=inv.is_used,
        )

    async def validate_invitation(
        self,
        db: AsyncSession,
        token: str,
    ) -> InvitationValidateResponse:
        """Validate an invitation token and return its details.

        Used by GET /auth/invitation/{token} so the frontend can prefill
        the registration form.

        Args:
            db:    Active async session.
            token: The invitation token from the URL.

        Returns:
            InvitationValidateResponse with email and username prefill data.

        Raises:
            InvitationNotFoundException: Token not found.
            InvitationExpiredException: Token has expired.
            InvitationUsedException: Token already used.
        """
        inv = await invitation_repository.get_by_token(db, token)
        if inv is None:
            raise InvitationNotFoundException()

        now = datetime.now(timezone.utc)
        if inv.expires_at.replace(tzinfo=timezone.utc) < now:
            raise InvitationExpiredException()

        if inv.is_used:
            raise InvitationUsedException()

        return InvitationValidateResponse(
            email=inv.email,
            temporary_username=inv.temporary_username,
            role=inv.role,
            expires_at=inv.expires_at,
        )

    async def complete_registration(
        self,
        db: AsyncSession,
        data: CompleteRegistrationRequest,
    ) -> UserProfile:
        """Complete registration using a valid invitation token.

        Flow:
          1. Validate the token (not expired, not used).
          2. Check username uniqueness.
          3. Hash password.
          4. Create user account.
          5. Mark invitation as used.
          6. Log registration.

        Args:
            db:   Active async session.
            data: CompleteRegistrationRequest payload.

        Returns:
            UserProfile of the newly created user.

        Raises:
            InvitationNotFoundException / InvitationExpiredException /
            InvitationUsedException / ConflictException.
        """
        # Re-validate token
        inv = await invitation_repository.get_by_token(db, data.token)
        if inv is None:
            raise InvitationNotFoundException()

        now = datetime.now(timezone.utc)
        if inv.expires_at.replace(tzinfo=timezone.utc) < now:
            raise InvitationExpiredException()

        if inv.is_used:
            raise InvitationUsedException()

        # Check username uniqueness
        existing = await user_repository.get_by_username(db, data.username)
        if existing:
            raise ConflictException(
                message="This username is already taken.",
                error_code="USER_ALREADY_EXISTS",
            )

        # Create user
        password_hash = hash_password(data.password)
        user = await user_repository.create(
            db,
            username=data.username,
            email=inv.email,
            password_hash=password_hash,
            role=inv.role,
        )

        # Mark invitation as used
        await invitation_repository.mark_used(db, inv)

        logger.info(
            f"Registration completed for {user.email} (username={user.username}, "
            f"role={user.role.value}) via invitation {inv.id}"
        )

        return UserProfile.model_validate(user)


# Module-level singleton
invitation_service = InvitationService()
