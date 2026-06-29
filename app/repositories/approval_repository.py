"""
app/repositories/approval_repository.py

Approval repository for SpendWise.

Responsible for all database operations on the Approval model.
No business logic — only ORM queries and CRUD.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.approval import Approval, ApprovalStatus


class ApprovalRepository:
    """Repository for Approval database operations."""

    async def create(
        self, db: AsyncSession, expense_id: uuid.UUID
    ) -> Approval:
        """Create a new PENDING approval record for an expense.

        Called automatically when an expense amount > 5000.

        Args:
            db:         The active async database session.
            expense_id: The UUID of the expense requiring approval.

        Returns:
            The newly created Approval instance (status=PENDING).
        """
        approval = Approval(
            expense_id=expense_id,
            status=ApprovalStatus.PENDING,
        )
        db.add(approval)
        await db.flush()
        await db.refresh(approval)
        return approval

    async def get_by_id(
        self, db: AsyncSession, approval_id: uuid.UUID
    ) -> Approval | None:
        """Fetch an approval by its UUID primary key.

        Args:
            db:          The active async database session.
            approval_id: The UUID to look up.

        Returns:
            The Approval instance if found, or None.
        """
        result = await db.execute(
            select(Approval).where(Approval.id == approval_id)
        )
        return result.scalar_one_or_none()

    async def get_pending(self, db: AsyncSession) -> list[Approval]:
        """Fetch all approvals with status=PENDING.

        Used by GET /approvals to show managers pending requests.

        Args:
            db: The active async database session.

        Returns:
            List of Approval records with PENDING status.
        """
        result = await db.execute(
            select(Approval)
            .where(Approval.status == ApprovalStatus.PENDING)
            .order_by(Approval.created_at.asc())
        )
        return list(result.scalars().all())

    async def update_status(
        self,
        db: AsyncSession,
        approval: Approval,
        status: ApprovalStatus,
        approver_id: uuid.UUID,
        rejection_reason: str | None = None,
        approved_at: datetime | None = None,
    ) -> Approval:
        """Update the status and metadata of an approval record.

        Args:
            db:               The active async database session.
            approval:         The Approval ORM instance to update.
            status:           The new ApprovalStatus (APPROVED or REJECTED).
            approver_id:      UUID of the manager/admin acting on this approval.
            rejection_reason: Required when status=REJECTED.
            approved_at:      Timestamp of the action (set for APPROVED).

        Returns:
            The updated and refreshed Approval instance.
        """
        approval.status = status
        approval.approver_id = approver_id
        if rejection_reason is not None:
            approval.rejection_reason = rejection_reason
        if approved_at is not None:
            approval.approved_at = approved_at
        db.add(approval)
        await db.flush()
        await db.refresh(approval)
        return approval

    async def get_by_expense_id(
        self, db: AsyncSession, expense_id: uuid.UUID
    ) -> Approval | None:
        """Fetch the approval record for a specific expense.

        Args:
            db:         The active async database session.
            expense_id: The UUID of the expense.

        Returns:
            The Approval instance if it exists, or None.
        """
        result = await db.execute(
            select(Approval).where(Approval.expense_id == expense_id)
        )
        return result.scalar_one_or_none()


# Module-level singleton
approval_repository = ApprovalRepository()
