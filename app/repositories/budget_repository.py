"""
app/repositories/budget_repository.py

Budget repository for SpendWise.

Responsible for all database operations on the Budget model.
No business logic — only ORM queries and CRUD.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.budget import Budget
from app.models.budget_request import BudgetIncreaseRequest


class BudgetRepository:
    """Repository for Budget database operations."""

    async def create(self, db: AsyncSession, **kwargs: Any) -> Budget:
        """Create and persist a new Budget record.

        Args:
            db:     The active async database session.
            kwargs: Column values for the new budget.

        Returns:
            The newly created and refreshed Budget instance.
        """
        budget = Budget(**kwargs)
        db.add(budget)
        await db.flush()
        await db.refresh(budget)
        return budget

    async def get_by_id(
        self, db: AsyncSession, budget_id: uuid.UUID
    ) -> Budget | None:
        """Fetch a budget by its UUID primary key.

        Args:
            db:        The active async database session.
            budget_id: The UUID to look up.

        Returns:
            The Budget instance if found, or None.
        """
        result = await db.execute(
            select(Budget).where(Budget.id == budget_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[Budget]:
        """Fetch all budgets belonging to a specific user.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user.

        Returns:
            List of Budget records for the user.
        """
        result = await db.execute(
            select(Budget)
            .where(Budget.user_id == user_id)
            .order_by(Budget.year.desc(), Budget.month.desc())
        )
        return list(result.scalars().all())

    async def get_for_period(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        month: int,
        year: int,
    ) -> Budget | None:
        """Fetch a budget for a specific user/category/month/year combination.

        Used by budget validation before persisting a new expense.

        Args:
            db:          The active async database session.
            user_id:     The user's UUID.
            category_id: The category's UUID.
            month:       Calendar month (1–12).
            year:        Calendar year.

        Returns:
            The matching Budget instance if it exists, or None.
        """
        result = await db.execute(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category_id == category_id,
                Budget.month == month,
                Budget.year == year,
            )
        )
        return result.scalar_one_or_none()

    async def upsert_for_period(
        self,
        db: AsyncSession,
        *,
        user_id: uuid.UUID,
        category_id: uuid.UUID,
        monthly_limit: Decimal,
        month: int,
        year: int,
        is_combined: bool = False,
    ) -> Budget:
        """Create a budget for the period or update an existing one."""
        budget = await self.get_for_period(db, user_id, category_id, month, year)
        if budget is None:
            budget = Budget(
                user_id=user_id,
                category_id=category_id,
                monthly_limit=monthly_limit,
                month=month,
                year=year,
                spent_amount=Decimal("0.00"),
                remaining_amount=monthly_limit,
                is_combined=is_combined,
            )
            db.add(budget)
            await db.flush()
            await db.refresh(budget)
            return budget

        budget.monthly_limit = monthly_limit
        budget.is_combined = is_combined
        budget.remaining_amount = monthly_limit - budget.spent_amount
        db.add(budget)
        await db.flush()
        await db.refresh(budget)
        return budget

    async def update(
        self,
        db: AsyncSession,
        budget: Budget,
        **kwargs: Any,
    ) -> Budget:
        """Update fields on an existing Budget record.

        Args:
            db:     The active async database session.
            budget: The Budget ORM instance to update.
            kwargs: Field name → new value mappings.

        Returns:
            The updated and refreshed Budget instance.
        """
        for field, value in kwargs.items():
            setattr(budget, field, value)
        db.add(budget)
        await db.flush()
        await db.refresh(budget)
        return budget

    async def create_request(
        self,
        db: AsyncSession,
        *,
        budget_id: uuid.UUID,
        requested_by_id: uuid.UUID,
        requested_amount: Decimal,
        reason: str | None,
    ) -> BudgetIncreaseRequest:
        request = BudgetIncreaseRequest(
            budget_id=budget_id,
            requested_by_id=requested_by_id,
            requested_amount=requested_amount,
            reason=reason,
        )
        db.add(request)
        await db.flush()
        await db.refresh(request)
        return request

    async def get_request_by_id(
        self,
        db: AsyncSession,
        request_id: uuid.UUID,
    ) -> BudgetIncreaseRequest | None:
        result = await db.execute(
            select(BudgetIncreaseRequest).where(BudgetIncreaseRequest.id == request_id)
        )
        return result.scalar_one_or_none()

    async def increment_spent(
        self,
        db: AsyncSession,
        budget: Budget,
        amount: Decimal,
    ) -> Budget:
        """Increment spent_amount and decrement remaining_amount by the given amount.

        Called by Budget_Service after a new expense is successfully persisted.

        Args:
            db:     The active async database session.
            budget: The Budget ORM instance to update.
            amount: The expense amount to add to spent_amount.

        Returns:
            The updated and refreshed Budget instance.
        """
        budget.spent_amount = budget.spent_amount + amount
        budget.remaining_amount = budget.remaining_amount - amount
        db.add(budget)
        await db.flush()
        await db.refresh(budget)
        return budget


# Module-level singleton
budget_repository = BudgetRepository()
