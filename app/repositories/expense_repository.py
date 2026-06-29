"""
app/repositories/expense_repository.py

Expense repository for SpendWise.

Responsible for all database operations on the Expense model.
No business logic — only ORM queries, filtering, pagination, and CRUD.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.expenses.schemas import ExpenseFilters
from app.models.expense import Expense, ExpenseStatus
from app.utils.pagination import get_offset


class ExpenseRepository:
    """Repository for Expense database operations.

    All methods are async and use AsyncSession.
    The session lifecycle is managed by get_db().
    """

    async def create(self, db: AsyncSession, **kwargs: Any) -> Expense:
        """Create and persist a new Expense record.

        Args:
            db:     The active async database session.
            kwargs: Column values for the new expense.

        Returns:
            The newly created and refreshed Expense instance.
        """
        expense = Expense(**kwargs)
        db.add(expense)
        await db.flush()
        await db.refresh(expense)
        return expense

    async def get_by_id(
        self, db: AsyncSession, expense_id: uuid.UUID
    ) -> Expense | None:
        """Fetch an expense by its UUID primary key.

        Args:
            db:         The active async database session.
            expense_id: The UUID to look up.

        Returns:
            The Expense instance if found, or None.
        """
        result = await db.execute(
            select(Expense).where(Expense.id == expense_id)
        )
        return result.scalar_one_or_none()

    async def list_with_filters(
        self,
        db: AsyncSession,
        filters: ExpenseFilters,
        user_id: uuid.UUID | None = None,
    ) -> tuple[list[Expense], int]:
        """Fetch a paginated, filtered list of expenses.

        Args:
            db:      The active async database session.
            filters: Filter/pagination/sort parameters.
            user_id: If provided, restricts results to this user's expenses.
                     If None, returns expenses for all users (Manager/Admin).

        Returns:
            A tuple of (list of Expense records, total count matching filters).
        """
        query = select(Expense)

        # Scope to a specific user if provided
        if user_id is not None:
            query = query.where(Expense.user_id == user_id)

        # Apply optional filters
        if filters.category_id:
            query = query.where(Expense.category_id == filters.category_id)
        if filters.start_date:
            query = query.where(Expense.expense_date >= filters.start_date)
        if filters.end_date:
            query = query.where(Expense.expense_date <= filters.end_date)
        if filters.status:
            query = query.where(Expense.status == filters.status)
        if filters.tag:
            query = query.where(Expense.tag == filters.tag)

        # Count total matching records (before pagination)
        count_result = await db.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = count_result.scalar_one()

        # Apply sorting
        sort_column = (
            Expense.expense_date if filters.sort_by == "expense_date" else Expense.amount
        )
        if filters.sort_order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Apply pagination
        offset = get_offset(filters.page, filters.page_size)
        query = query.offset(offset).limit(filters.page_size)

        result = await db.execute(query)
        return list(result.scalars().all()), total

    async def update(
        self,
        db: AsyncSession,
        expense: Expense,
        **kwargs: Any,
    ) -> Expense:
        """Update fields on an existing Expense record.

        Args:
            db:      The active async database session.
            expense: The Expense ORM instance to update.
            kwargs:  Field name → new value mappings.

        Returns:
            The updated and refreshed Expense instance.
        """
        for field, value in kwargs.items():
            setattr(expense, field, value)
        db.add(expense)
        await db.flush()
        await db.refresh(expense)
        return expense

    async def delete(self, db: AsyncSession, expense: Expense) -> None:
        """Permanently delete an expense record.

        Args:
            db:      The active async database session.
            expense: The Expense ORM instance to delete.
        """
        await db.delete(expense)
        await db.flush()

    async def get_by_user(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[Expense]:
        """Fetch all expenses belonging to a specific user.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user.

        Returns:
            List of Expense records for the user.
        """
        result = await db.execute(
            select(Expense)
            .where(Expense.user_id == user_id)
            .order_by(Expense.expense_date.desc())
        )
        return list(result.scalars().all())


# Module-level singleton
expense_repository = ExpenseRepository()
