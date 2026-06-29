"""
app/repositories/recurring_repository.py

Recurring expense repository for SpendWise.

All database operations for RecurringExpense. No business logic.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.recurring_expense import RecurringExpense


class RecurringExpenseRepository:
    """Repository for RecurringExpense database operations."""

    async def create(self, db: AsyncSession, **kwargs: Any) -> RecurringExpense:
        """Create and persist a new RecurringExpense record.

        Args:
            db:     Active async session.
            kwargs: Column values.

        Returns:
            The newly created RecurringExpense instance.
        """
        rec = RecurringExpense(**kwargs)
        db.add(rec)
        await db.flush()
        await db.refresh(rec)
        return rec

    async def get_by_id(
        self, db: AsyncSession, rec_id: uuid.UUID
    ) -> RecurringExpense | None:
        """Fetch a schedule by UUID.

        Args:
            db:     Active async session.
            rec_id: UUID to look up.

        Returns:
            RecurringExpense if found, or None.
        """
        result = await db.execute(
            select(RecurringExpense).where(RecurringExpense.id == rec_id)
        )
        return result.scalar_one_or_none()

    async def get_by_expense_id(
        self, db: AsyncSession, expense_id: uuid.UUID
    ) -> RecurringExpense | None:
        """Fetch the recurring schedule for a specific expense (one-to-one).

        Args:
            db:         Active async session.
            expense_id: UUID of the expense.

        Returns:
            RecurringExpense if it exists, or None.
        """
        result = await db.execute(
            select(RecurringExpense).where(
                RecurringExpense.expense_id == expense_id
            )
        )
        return result.scalar_one_or_none()

    async def list_all(self, db: AsyncSession) -> list[RecurringExpense]:
        """Fetch all recurring schedules.

        Args:
            db: Active async session.

        Returns:
            List of all RecurringExpense records.
        """
        result = await db.execute(
            select(RecurringExpense).order_by(RecurringExpense.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_due(
        self, db: AsyncSession, as_of: date
    ) -> list[RecurringExpense]:
        """Fetch all active, non-expired schedules due for execution.

        A schedule is due when:
          - is_active = True
          - next_run_date <= as_of
          - end_date is None OR end_date >= as_of

        Args:
            db:    Active async session.
            as_of: The reference date (normally today).

        Returns:
            List of RecurringExpense records due for processing.
        """
        query = select(RecurringExpense).where(
            RecurringExpense.is_active == True,  # noqa: E712
            RecurringExpense.next_run_date <= as_of,
        )
        # Filter out expired (end_date < as_of)
        # SQLAlchemy handles nullable end_date with OR condition
        from sqlalchemy import or_
        query = query.where(
            or_(
                RecurringExpense.end_date.is_(None),
                RecurringExpense.end_date >= as_of,
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def update(
        self,
        db: AsyncSession,
        rec: RecurringExpense,
        **kwargs: Any,
    ) -> RecurringExpense:
        """Update fields on an existing RecurringExpense record.

        Args:
            db:     Active async session.
            rec:    The RecurringExpense instance to update.
            kwargs: Field → value mappings.

        Returns:
            The updated RecurringExpense instance.
        """
        for field, value in kwargs.items():
            setattr(rec, field, value)
        db.add(rec)
        await db.flush()
        await db.refresh(rec)
        return rec

    async def delete(self, db: AsyncSession, rec: RecurringExpense) -> None:
        """Permanently delete a recurring schedule.

        Args:
            db:  Active async session.
            rec: The RecurringExpense instance to delete.
        """
        await db.delete(rec)
        await db.flush()


# Module-level singleton
recurring_repository = RecurringExpenseRepository()
