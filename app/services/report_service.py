"""
app/services/report_service.py

Report service for SpendWise.

Handles analytics aggregation and CSV export:
  - get_analytics: aggregates total amounts, counts, and breakdowns by
    category, user, and month
  - export_csv: generates a downloadable CSV via StreamingResponse

Business rules:
  - Only MANAGER and ADMIN can access reports (enforced by require_manager in router)
  - When no expenses match the filters, return zeros and empty lists (no error)

Architecture: Delegates all DB queries to report_repository.
"""
from __future__ import annotations

from decimal import Decimal

from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.reports.schemas import ReportFilters, ReportResponse
from app.repositories.report_repository import report_repository
from app.utils.csv_utils import generate_csv_stream


class ReportService:
    """Service for analytics aggregation and CSV export.

    Delegates all database queries to report_repository.
    Contains no ORM queries or session access.
    """

    async def get_analytics(
        self,
        db: AsyncSession,
        filters: ReportFilters,
    ) -> ReportResponse:
        """Aggregate expense analytics with optional filters.

        Calculates:
          - total_amount and total_count across all matching expenses
          - by_category: spending breakdown per category
          - by_user: spending breakdown per user
          - by_month: spending breakdown per calendar month

        If no expenses match the filters, returns zeros and empty lists
        (Requirement 10.5 — never returns an error on empty result).

        Args:
            db:      The active async database session.
            filters: Optional filter parameters.

        Returns:
            A ReportResponse with full analytics data.
        """
        by_category = await report_repository.aggregate_by_category(db, filters)
        by_user = await report_repository.aggregate_by_user(db, filters)
        by_month = await report_repository.aggregate_by_month(db, filters)

        # Compute totals from category breakdown (Property 14: consistent totals)
        total_amount = sum(item.amount for item in by_category)
        total_count = sum(item.count for item in by_category)

        return ReportResponse(
            total_amount=Decimal(str(total_amount)) if total_amount else Decimal("0"),
            total_count=total_count,
            by_category=by_category,
            by_user=by_user,
            by_month=by_month,
        )

    async def export_csv(
        self,
        db: AsyncSession,
        filters: ReportFilters,
    ) -> StreamingResponse:
        """Generate a downloadable CSV of expenses matching the filters.

        Uses FastAPI StreamingResponse with a generator to avoid loading
        all records into memory at once.

        Args:
            db:      The active async database session.
            filters: Optional filter parameters.

        Returns:
            A StreamingResponse with CSV content and download headers.
        """
        expenses = await report_repository.get_expenses_for_report(db, filters)
        csv_generator = generate_csv_stream(expenses)
        return StreamingResponse(
            content=csv_generator,
            media_type="text/csv",
            headers={
                "Content-Disposition": 'attachment; filename="expenses_export.csv"'
            },
        )


# Module-level singleton
report_service = ReportService()
