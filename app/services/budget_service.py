"""
app/services/budget_service.py

Budget service for SpendWise.

Handles all business logic for monthly category budgets:
  - Creating budgets
  - Listing user budgets
  - Validating expenses against the budget (raises BudgetExceededException)
  - Incrementing spent amount after a successful expense
  - Updating budget limits

Core business rule (Requirement 8.5):
  If a budget exists for the category/month/year AND
  spent_amount + new_expense_amount > monthly_limit
  → raise BudgetExceededException (HTTP 400, BUDGET_EXCEEDED)
  → the expense is NOT persisted

Architecture: Delegates all DB operations to budget_repository.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.budgets.schemas import (
    BudgetCreate,
    BudgetIncreaseRequestCreate,
    BudgetIncreaseReview,
    BudgetUpdate,
)
from app.exceptions.exceptions import (
    BudgetExceededException,
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.models.budget import Budget
from app.models.budget_request import BudgetIncreaseRequest, BudgetIncreaseStatus
from app.models.user import User, UserRole
from app.repositories.budget_repository import budget_repository


class BudgetService:
    """Service for budget management and enforcement.

    All database operations are delegated to budget_repository.
    """

    async def create_budget(
        self,
        db: AsyncSession,
        user: User,
        data: BudgetCreate,
    ) -> Budget:
        """Create a new monthly category budget.

        Sets remaining_amount = monthly_limit on creation.

        Args:
            db:   The active async database session.
            user: The authenticated user (owner).
            data: The validated BudgetCreate payload.

        Returns:
            The newly created Budget ORM instance.
        """
        return await budget_repository.create(
            db,
            user_id=user.id,
            category_id=data.category_id,
            monthly_limit=data.monthly_limit,
            month=data.month,
            year=data.year,
            spent_amount=Decimal("0.00"),
            remaining_amount=data.monthly_limit,  # Initial remaining = full limit
        )

    async def create_budget_for_user(
        self,
        db: AsyncSession,
        target_user_id: uuid.UUID,
        data: BudgetCreate,
        is_combined: bool = False,
    ) -> Budget:
        """Create or update a budget for a specific user (admin operation)."""
        return await budget_repository.upsert_for_period(
            db,
            user_id=target_user_id,
            category_id=data.category_id,
            monthly_limit=data.monthly_limit,
            month=data.month,
            year=data.year,
            is_combined=is_combined,
        )

    async def get_budgets(self, db: AsyncSession, user: User) -> list[Budget]:
        """Retrieve all budgets for the authenticated user.

        Args:
            db:   The active async database session.
            user: The authenticated user.

        Returns:
            List of Budget records for the user.
        """
        return await budget_repository.get_by_user(db, user.id)

    async def get_budget(
        self, db: AsyncSession, user: User, budget_id: uuid.UUID
    ) -> Budget:
        """Retrieve a single budget by ID (ownership enforced).

        Args:
            db:        The active async database session.
            user:      The authenticated user.
            budget_id: The UUID of the budget to retrieve.

        Returns:
            The Budget ORM instance.

        Raises:
            NotFoundException: If the budget doesn't exist or isn't owned by the user.
        """
        budget = await budget_repository.get_by_id(db, budget_id)
        if budget is None or budget.user_id != user.id:
            raise NotFoundException(f"Budget '{budget_id}' not found.")
        return budget

    async def validate_budget(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        month: int,
        year: int,
        amount: Decimal,
    ) -> None:
        """Validate that an expense amount does not exceed the monthly budget.

        If no budget exists for the period, validation passes silently
        (Requirement 8.7 — no budget = no limit).

        If a budget exists: spent_amount + amount > monthly_limit raises
        BudgetExceededException BEFORE the expense is persisted.

        Args:
            db:          The active async database session.
            user_id:     The user's UUID.
            category_id: The category's UUID.
            month:       Calendar month (1–12).
            year:        Calendar year.
            amount:      The new expense amount to validate.

        Raises:
            BudgetExceededException: If adding this expense would exceed the budget.
        """
        budget = await budget_repository.get_for_period(
            db, user_id, category_id, month, year
        )
        if budget is None:
            return  # No budget set — no restriction

        projected_spent = budget.spent_amount + amount
        if projected_spent > budget.monthly_limit:
            remaining = budget.remaining_amount
            raise BudgetExceededException(
                message=(
                    f"This expense of {amount:.2f} exceeds the monthly budget. "
                    f"Remaining: {remaining:.2f}, Limit: {budget.monthly_limit:.2f}."
                )
            )

    async def increment_spent(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        month: int,
        year: int,
        amount: Decimal,
    ) -> Budget | None:
        """Increment spent_amount on a budget after a successful expense.

        Called by Expense_Service after persisting the expense.
        If no budget exists, this is a no-op.

        Args:
            db:          The active async database session.
            user_id:     The user's UUID.
            category_id: The category's UUID.
            month:       Calendar month.
            year:        Calendar year.
            amount:      The expense amount to add to spent_amount.

        Returns:
            The updated Budget instance, or None if no budget exists.
        """
        budget = await budget_repository.get_for_period(
            db, user_id, category_id, month, year
        )
        if budget is None:
            return None
        return await budget_repository.increment_spent(db, budget, amount)

    async def create_budget_request(
        self,
        db: AsyncSession,
        user: User,
        data: BudgetIncreaseRequestCreate,
    ) -> BudgetIncreaseRequest:
        """Create a pending budget increase request for the current user."""
        budget = await self.get_budget(db, user, data.budget_id)
        request = await budget_repository.create_request(
            db,
            budget_id=budget.id,
            requested_by_id=user.id,
            requested_amount=data.requested_amount,
            reason=data.reason,
        )
        return request

    async def review_budget_request(
        self,
        db: AsyncSession,
        admin_user: User,
        request_id: uuid.UUID,
        data: BudgetIncreaseReview,
    ) -> BudgetIncreaseRequest:
        """Approve or reject a budget increase request."""
        if admin_user.role != UserRole.ADMIN:
            raise ForbiddenException("This action requires Admin privileges.")

        request = await budget_repository.get_request_by_id(db, request_id)
        if request is None:
            raise NotFoundException("Budget increase request not found.")
        if request.status != BudgetIncreaseStatus.PENDING:
            raise ValidationException("This request has already been reviewed.")

        request.status = (
            BudgetIncreaseStatus.APPROVED
            if data.decision.upper() == "APPROVED"
            else BudgetIncreaseStatus.REJECTED
        )
        request.admin_note = data.admin_note
        request.reviewed_by_id = admin_user.id
        request.reviewed_at = datetime.utcnow()

        if request.status == BudgetIncreaseStatus.APPROVED:
            budget = request.budget
            budget.monthly_limit = request.requested_amount
            budget.remaining_amount = request.requested_amount - budget.spent_amount
            db.add(budget)

        db.add(request)
        await db.flush()
        await db.refresh(request)
        return request

    async def update_budget(
        self,
        db: AsyncSession,
        user: User,
        budget_id: uuid.UUID,
        data: BudgetUpdate,
    ) -> Budget:
        """Update a budget's monthly limit and recalculate remaining_amount.

        Args:
            db:        The active async database session.
            user:      The authenticated user (ownership enforced).
            budget_id: The UUID of the budget to update.
            data:      The validated BudgetUpdate payload.

        Returns:
            The updated Budget ORM instance.

        Raises:
            NotFoundException: If budget not found or not owned by user.
        """
        budget = await self.get_budget(db, user, budget_id)
        if data.monthly_limit is not None:
            new_remaining = data.monthly_limit - budget.spent_amount
            budget = await budget_repository.update(
                db,
                budget,
                monthly_limit=data.monthly_limit,
                remaining_amount=new_remaining,
            )
        return budget


# Module-level singleton
budget_service = BudgetService()
