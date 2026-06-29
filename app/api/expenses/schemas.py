"""
app/api/expenses/schemas.py

Pydantic V2 schemas for the SpendWise expenses endpoints.

Schemas:
  ExpenseCreate   — Body for POST /expenses
  ExpenseUpdate   — Body for PUT /expenses/{id}
  ExpenseResponse — Response for all expense endpoints
  ExpenseFilters  — Query parameters for GET /expenses
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.expense import ExpenseStatus
from app.models.recurring_expense import RecurringFrequency


class ExpenseCreate(BaseModel):
    """Request body for creating a new expense (POST /expenses).

    Business rules enforced at the service layer (not here):
      - amount > 5000 → status = PENDING_APPROVAL + approval record created
      - Budget validation runs before persistence
      - If is_recurring=True, frequency must be provided

    Attributes:
        title:          Short description (required).
        description:    Optional longer description.
        amount:         Positive decimal amount (> 0).
        expense_date:   Date of the spending event.
        category_id:    UUID of the owning category.
        payment_method: Optional payment method string.
        tag:            Optional tag for filtering/grouping.
        is_recurring:   Whether a recurring schedule should be created.
        frequency:      Required when is_recurring=True.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Grocery Shopping",
                "description": "Weekly groceries from Big Bazaar",
                "amount": 1500.00,
                "expense_date": "2024-01-15",
                "category_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "payment_method": "UPI",
                "tag": "food",
                "is_recurring": False,
            }
        }
    )

    title: str = Field(..., min_length=1, max_length=255, description="Expense title.")
    description: str | None = Field(default=None, description="Optional description.")
    amount: Decimal = Field(..., gt=0, decimal_places=2, description="Expense amount (must be > 0).")
    expense_date: date = Field(..., description="Date of the expense.")
    category_id: uuid.UUID = Field(..., description="UUID of the expense category.")
    payment_method: str | None = Field(default=None, max_length=50, description="Payment method used.")
    tag: str | None = Field(default=None, max_length=100, description="Optional tag for grouping.")
    is_recurring: bool = Field(default=False, description="Whether this expense recurs.")
    frequency: RecurringFrequency | None = Field(
        default=None,
        description="Recurrence frequency (required when is_recurring=True).",
    )

    @model_validator(mode="after")
    def validate_recurring_frequency(self) -> "ExpenseCreate":
        """Ensure frequency is provided when is_recurring is True."""
        if self.is_recurring and self.frequency is None:
            raise ValueError("frequency is required when is_recurring is True.")
        if not self.is_recurring and self.frequency is not None:
            raise ValueError("frequency should only be set when is_recurring is True.")
        return self


class ExpenseUpdate(BaseModel):
    """Request body for updating an expense (PUT /expenses/{id}).

    All fields are optional — only provided fields are updated.
    Budget and approval rules are re-evaluated if amount changes.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "Updated Grocery Shopping",
                "amount": 1800.00,
                "tag": "food",
            }
        }
    )

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    amount: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    expense_date: date | None = None
    payment_method: str | None = Field(default=None, max_length=50)
    tag: str | None = Field(default=None, max_length=100)


class ExpenseResponse(BaseModel):
    """Full expense record returned by all expense endpoints."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "user_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "category_id": "9ab12f64-5717-4562-b3fc-2c963f66afa6",
                "title": "Grocery Shopping",
                "description": "Weekly groceries",
                "amount": "1500.00",
                "expense_date": "2024-01-15",
                "payment_method": "UPI",
                "status": "COMPLETED",
                "tag": "food",
                "is_recurring": False,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID
    user_id: uuid.UUID
    category_id: uuid.UUID
    title: str
    description: str | None
    amount: Decimal
    expense_date: date
    payment_method: str | None
    status: ExpenseStatus
    tag: str | None
    is_recurring: bool
    created_at: datetime
    updated_at: datetime


class ExpenseFilters(BaseModel):
    """Query parameters for filtering and paginating expenses (GET /expenses).

    All fields are optional. When multiple filters are provided,
    all conditions are applied simultaneously (AND logic).
    """

    category_id: uuid.UUID | None = Field(default=None, description="Filter by category UUID.")
    start_date: date | None = Field(default=None, description="Include expenses on or after this date.")
    end_date: date | None = Field(default=None, description="Include expenses on or before this date.")
    status: ExpenseStatus | None = Field(default=None, description="Filter by expense status.")
    tag: str | None = Field(default=None, max_length=100, description="Filter by tag.")
    page: int = Field(default=1, ge=1, description="Page number (1-indexed).")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page (max 100).")
    sort_by: Literal["expense_date", "amount"] = Field(
        default="expense_date", description="Field to sort by."
    )
    sort_order: Literal["asc", "desc"] = Field(
        default="desc", description="Sort direction."
    )
