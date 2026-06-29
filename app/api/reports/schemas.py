"""
app/api/reports/schemas.py

Pydantic V2 schemas for the SpendWise reports endpoints.

Schemas:
  ReportFilters  — Query parameters for GET /reports and GET /reports/export
  BreakdownItem  — A single line item in an analytics breakdown
  ReportResponse — Full analytics response
"""
from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ReportFilters(BaseModel):
    """Query parameters for filtering report data.

    All filters are optional. When multiple filters are provided,
    all conditions are applied simultaneously (AND logic).

    Attributes:
        username:    Filter expenses by the owner's username.
        category_id: Filter expenses by category UUID.
        start_date:  Include expenses on or after this date.
        end_date:    Include expenses on or before this date.
    """

    username: str | None = Field(default=None, description="Filter by username.")
    category_id: uuid.UUID | None = Field(
        default=None, description="Filter by category UUID."
    )
    start_date: date | None = Field(
        default=None, description="Include expenses on or after this date."
    )
    end_date: date | None = Field(
        default=None, description="Include expenses on or before this date."
    )


class BreakdownItem(BaseModel):
    """A single aggregated item in a spending breakdown.

    Attributes:
        label:  Human-readable label (category name, username, or month/year).
        amount: Total expense amount for this group.
        count:  Number of expense transactions in this group.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"label": "Groceries", "amount": "12500.00", "count": 8}
        }
    )

    label: str = Field(..., description="Group label.")
    amount: Decimal = Field(..., description="Total amount for this group.")
    count: int = Field(..., description="Number of transactions.")


class ReportResponse(BaseModel):
    """Analytics summary returned by GET /reports.

    When no expenses match the filters, all numeric values are 0
    and breakdown lists are empty (no error raised).

    Attributes:
        total_amount:   Sum of all matching expense amounts.
        total_count:    Total number of matching expense transactions.
        by_category:    Spending breakdown per category.
        by_user:        Spending breakdown per user.
        by_month:       Spending breakdown per calendar month.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_amount": "45000.00",
                "total_count": 30,
                "by_category": [
                    {"label": "Groceries", "amount": "15000.00", "count": 10}
                ],
                "by_user": [
                    {"label": "john_doe", "amount": "25000.00", "count": 18}
                ],
                "by_month": [
                    {"label": "2024-01", "amount": "22000.00", "count": 14}
                ],
            }
        }
    )

    total_amount: Decimal = Field(default=Decimal("0"), description="Total expense amount.")
    total_count: int = Field(default=0, description="Total transaction count.")
    by_category: list[BreakdownItem] = Field(
        default_factory=list, description="Breakdown by category."
    )
    by_user: list[BreakdownItem] = Field(
        default_factory=list, description="Breakdown by user."
    )
    by_month: list[BreakdownItem] = Field(
        default_factory=list, description="Breakdown by month."
    )
