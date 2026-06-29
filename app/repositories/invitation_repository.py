"""
app/repositories/invitation_repository.py

Invitation repository for SpendWise.

All database operations for UserInvitation. No business logic.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invitation import UserInvitation


class InvitationRepository:
    """Repository for UserInvitation database operations."""

    async def create(self, db: AsyncSession, **kwargs: Any) -> UserInvitation:
        """Create and persist a new UserInvitation record.

        Args:
            db:     Active async session.
            kwargs: Column values for the invitation.

        Returns:
            The newly created and refreshed UserInvitation instance.
        """
        invitation = UserInvitation(**kwargs)
        db.add(invitation)
        await db.flush()
        await db.refresh(invitation)
        return invitation

    async def get_by_token(
        self, db: AsyncSession, token: str
    ) -> UserInvitation | None:
        """Fetch an invitation by its secure token.

        Args:
            db:    Active async session.
            token: The invitation token string.

        Returns:
            UserInvitation if found, or None.
        """
        result = await db.execute(
            select(UserInvitation).where(UserInvitation.token == token)
        )
        return result.scalar_one_or_none()

    async def get_by_id(
        self, db: AsyncSession, invitation_id: uuid.UUID
    ) -> UserInvitation | None:
        """Fetch an invitation by UUID.

        Args:
            db:            Active async session.
            invitation_id: UUID to look up.

        Returns:
            UserInvitation if found, or None.
        """
        result = await db.execute(
            select(UserInvitation).where(UserInvitation.id == invitation_id)
        )
        return result.scalar_one_or_none()

    async def list_by_creator(
        self, db: AsyncSession, created_by: uuid.UUID
    ) -> list[UserInvitation]:
        """Fetch all invitations created by a specific admin.

        Args:
            db:         Active async session.
            created_by: UUID of the admin.

        Returns:
            List of UserInvitation records.
        """
        result = await db.execute(
            select(UserInvitation)
            .where(UserInvitation.created_by == created_by)
            .order_by(UserInvitation.created_at.desc())
        )
        return list(result.scalars().all())

    async def mark_used(
        self, db: AsyncSession, invitation: UserInvitation
    ) -> UserInvitation:
        """Mark an invitation as used.

        Args:
            db:         Active async session.
            invitation: The invitation to mark.

        Returns:
            The updated UserInvitation.
        """
        invitation.is_used = True
        db.add(invitation)
        await db.flush()
        await db.refresh(invitation)
        return invitation


# Module-level singleton
invitation_repository = InvitationRepository()
