"""
app/repositories/report_repository.py

Report repository for SpendWise.

Responsible for aggregated expense queries used by the Report_Service.
No business logic — only ORM queries, filters, and GROUP BY aggregations.
"""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.reports.schemas import BreakdownItem, ReportFilters
from app.models.category import Category
from app.models.expense import Expense
from app.models.user import User


class ReportRepository:
    """Repository for expense analytics and report data queries."""

    def _apply_filters(self, query, filters: ReportFilters):
        """Apply common report filters to a SQLAlchemy query.

        Args:
            query:   The base SQLAlchemy select query.
            filters: The ReportFilters instance with optional filter values.

        Returns:
            The query with all applicable WHERE clauses applied.
        """
        if filters.username:
            query = query.join(User, Expense.user_id == User.id).where(
                User.username == filters.username
            )
        if filters.category_id:
            query = query.where(Expense.category_id == filters.category_id)
        if filters.start_date:
            query = query.where(Expense.expense_date >= filters.start_date)
        if filters.end_date:
            query = query.where(Expense.expense_date <= filters.end_date)
        return query

    async def get_expenses_for_report(
        self, db: AsyncSession, filters: ReportFilters
    ) -> list[Expense]:
        """Fetch all expenses matching the report filters (for CSV export).

        Args:
            db:      The active async database session.
            filters: The report filter parameters.

        Returns:
            List of Expense records matching all active filters.
        """
        query = select(Expense).order_by(Expense.expense_date.desc())
        query = self._apply_filters(query, filters)
        result = await db.execute(query)
        return list(result.scalars().all())

    async def aggregate_by_category(
        self, db: AsyncSession, filters: ReportFilters
    ) -> list[BreakdownItem]:
        """Aggregate total expense amount and count grouped by category name.

        Args:
            db:      The active async database session.
            filters: The report filter parameters.

        Returns:
            List of BreakdownItem with category name as label.
        """
        query = (
            select(
                Category.name.label("label"),
                func.sum(Expense.amount).label("amount"),
                func.count(Expense.id).label("count"),
            )
            .join(Category, Expense.category_id == Category.id)
            .group_by(Category.name)
            .order_by(func.sum(Expense.amount).desc())
        )
        query = self._apply_filters(query, filters)
        result = await db.execute(query)
        return [
            BreakdownItem(
                label=row.label,
                amount=Decimal(str(row.amount or 0)),
                count=row.count,
            )
            for row in result.all()
        ]

    async def aggregate_by_user(
        self, db: AsyncSession, filters: ReportFilters
    ) -> list[BreakdownItem]:
        """Aggregate total expense amount and count grouped by username.

        Args:
            db:      The active async database session.
            filters: The report filter parameters.

        Returns:
            List of BreakdownItem with username as label.
        """
        query = (
            select(
                User.username.label("label"),
                func.sum(Expense.amount).label("amount"),
                func.count(Expense.id).label("count"),
            )
            .join(User, Expense.user_id == User.id)
            .group_by(User.username)
            .order_by(func.sum(Expense.amount).desc())
        )
        query = self._apply_filters(query, filters)
        result = await db.execute(query)
        return [
            BreakdownItem(
                label=row.label,
                amount=Decimal(str(row.amount or 0)),
                count=row.count,
            )
            for row in result.all()
        ]

    async def aggregate_by_month(
        self, db: AsyncSession, filters: ReportFilters
    ) -> list[BreakdownItem]:
        """Aggregate total expense amount and count grouped by year-month.

        Args:
            db:      The active async database session.
            filters: The report filter parameters.

        Returns:
            List of BreakdownItem with 'YYYY-MM' string as label.
        """
        # Use strftime for SQLite compatibility; PostgreSQL also supports strftime
        # For PostgreSQL production, this produces the same YYYY-MM format
        month_label = func.strftime("%Y-%m", Expense.expense_date)
        query = (
            select(
                month_label.label("label"),
                func.sum(Expense.amount).label("amount"),
                func.count(Expense.id).label("count"),
            )
            .group_by(month_label)
            .order_by(month_label.desc())
        )
        query = self._apply_filters(query, filters)
        result = await db.execute(query)
        return [
            BreakdownItem(
                label=row.label,
                amount=Decimal(str(row.amount or 0)),
                count=row.count,
            )
            for row in result.all()
        ]


# Module-level singleton
report_repository = ReportRepository()
