"""
app/services/approval_service.py

Approval service for SpendWise.

Handles the expense approval workflow:
  - Creating approval records when an expense exceeds the threshold
  - Listing pending approvals for managers/admins
  - Processing approve/reject actions

Business rules:
  - Only MANAGER and ADMIN can approve/reject (enforced by require_manager in router)
  - Rejection requires a non-empty rejection_reason
  - On APPROVE: approval.status=APPROVED, expense.status=APPROVED, approved_at=now
  - On REJECT:  approval.status=REJECTED, expense.status=REJECTED, rejection_reason stored

Architecture: Delegates all DB operations to approval_repository and expense_repository.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.approvals.schemas import ApprovalActionRequest
from app.exceptions.exceptions import ApprovalException, NotFoundException
from app.models.approval import Approval, ApprovalStatus
from app.models.expense import ExpenseStatus
from app.models.user import User
from app.repositories.approval_repository import approval_repository
from app.repositories.expense_repository import expense_repository


class ApprovalService:
    """Service handling the expense approval workflow.

    Delegates all database operations to approval_repository and expense_repository.
    """

    async def create_approval(
        self, db: AsyncSession, expense_id: uuid.UUID
    ) -> Approval:
        """Create a PENDING approval record for an expense.

        Called by Expense_Service when expense amount > 5000.

        Args:
            db:         The active async database session.
            expense_id: The UUID of the expense requiring approval.

        Returns:
            The newly created Approval instance.
        """
        return await approval_repository.create(db, expense_id)

    async def get_pending_approvals(self, db: AsyncSession) -> list[Approval]:
        """Retrieve all PENDING approval records.

        Args:
            db: The active async database session.

        Returns:
            List of Approval records with status=PENDING.
        """
        return await approval_repository.get_pending(db)

    async def process_action(
        self,
        db: AsyncSession,
        approver: User,
        approval_id: uuid.UUID,
        action: ApprovalActionRequest,
    ) -> Approval:
        """Process an approve or reject action on a pending approval.

        Flow:
          1. Fetch the approval record; raise NotFoundException if not found.
          2. Validate rejection_reason presence for REJECTED status.
          3. Update approval status, approver_id, and approved_at.
          4. Update the linked expense status to match.
          5. Log the action.

        Args:
            db:          The active async database session.
            approver:    The authenticated manager/admin acting on this approval.
            approval_id: The UUID of the approval to act on.
            action:      The validated ApprovalActionRequest (APPROVED or REJECTED).

        Returns:
            The updated Approval instance.

        Raises:
            NotFoundException:  If the approval record does not exist.
            ApprovalException:  If rejecting without a rejection_reason.
        """
        approval = await approval_repository.get_by_id(db, approval_id)
        if approval is None:
            raise NotFoundException(f"Approval '{approval_id}' not found.")

        # Extra server-side check (schema validator also checks, belt-and-suspenders)
        if action.status == ApprovalStatus.REJECTED:
            if not action.rejection_reason or not action.rejection_reason.strip():
                raise ApprovalException(
                    message="A rejection reason is required when rejecting an expense.",
                    error_code="REJECTION_REASON_REQUIRED",
                )

        now = datetime.now(timezone.utc)
        approved_at = now if action.status == ApprovalStatus.APPROVED else None

        # Update approval record
        approval = await approval_repository.update_status(
            db,
            approval,
            status=action.status,
            approver_id=approver.id,
            rejection_reason=action.rejection_reason,
            approved_at=approved_at,
        )

        # Mirror status on the linked expense
        expense = await expense_repository.get_by_id(db, approval.expense_id)
        if expense:
            new_expense_status = (
                ExpenseStatus.APPROVED
                if action.status == ApprovalStatus.APPROVED
                else ExpenseStatus.REJECTED
            )
            await expense_repository.update(db, expense, status=new_expense_status)

        # Audit log
        logger.info(
            f"Approval {approval_id}: {action.status.value} by approver {approver.id} "
            f"for expense {approval.expense_id}"
        )

        return approval


# Module-level singleton
approval_service = ApprovalService()
