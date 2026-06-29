"""
app/api/budgets/schemas.py

Pydantic V2 schemas for the SpendWise budgets endpoints.

Schemas:
  BudgetCreate   — Body for POST /budgets
  BudgetUpdate   — Body for PUT /budgets/{id}
  BudgetResponse — Response for all budget endpoints
"""
from __future__ import annotations

import uuid
from decimal import Decimal

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BudgetCreate(BaseModel):
    """Request body for creating a monthly category budget (POST /budgets).

    One budget is allowed per user/category/month/year combination.
    The budget enforcement rule: if spent_amount + new_expense > monthly_limit,
    BudgetExceededException is raised (HTTP 400, BUDGET_EXCEEDED).

    Attributes:
        category_id:   UUID of the category this budget covers.
        monthly_limit: Maximum allowed spend (must be > 0).
        month:         Calendar month (1–12).
        year:          Calendar year (e.g., 2024).
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "monthly_limit": 5000.00,
                "month": 1,
                "year": 2024,
            }
        }
    )

    category_id: uuid.UUID = Field(..., description="UUID of the category.")
    monthly_limit: Decimal = Field(
        ..., gt=0, decimal_places=2, description="Monthly spending limit (must be > 0)."
    )
    month: int = Field(..., ge=1, le=12, description="Calendar month (1–12).")
    year: int = Field(..., ge=2000, le=2100, description="Calendar year.")


class BudgetUpdate(BaseModel):
    """Request body for updating a budget (PUT /budgets/{id}).

    Only monthly_limit can be updated. Changing it recalculates remaining_amount.
    """

    model_config = ConfigDict(
        json_schema_extra={"example": {"monthly_limit": 6000.00}}
    )

    monthly_limit: Decimal | None = Field(
        default=None, gt=0, decimal_places=2, description="New monthly limit."
    )


class AdminBudgetCreate(BudgetCreate):
    """Admin can create or update a budget for a specific user."""

    user_id: uuid.UUID = Field(..., description="UUID of the target user.")
    is_combined: bool = Field(default=False, description="Whether this budget is shared/combined.")


class BudgetResponse(BaseModel):
    """Full budget record returned by all budget endpoints."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "user_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "category_id": "9ab12f64-5717-4562-b3fc-2c963f66afa6",
                "monthly_limit": "5000.00",
                "month": 1,
                "year": 2024,
                "spent_amount": "1500.00",
                "remaining_amount": "3500.00",
                "is_combined": False,
                "is_low_budget": True,
                "warning_message": "Budget is running low. Consider requesting an increase.",
            }
        },
    )

    id: uuid.UUID
    user_id: uuid.UUID
    category_id: uuid.UUID
    monthly_limit: Decimal
    month: int
    year: int
    spent_amount: Decimal
    remaining_amount: Decimal
    is_combined: bool
    is_low_budget: bool
    warning_message: str | None = None


class BudgetIncreaseRequestCreate(BaseModel):
    """Request body for creating a budget increase request."""

    budget_id: uuid.UUID = Field(..., description="Budget record to increase.")
    requested_amount: Decimal = Field(..., gt=0, decimal_places=2, description="New monthly limit requested.")
    reason: str | None = Field(default=None, max_length=500, description="Reason for the increase.")


class BudgetIncreaseRequestResponse(BaseModel):
    """Response returned for budget increase requests."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    budget_id: uuid.UUID
    requested_by_id: uuid.UUID
    requested_amount: Decimal
    reason: str | None = None
    status: str
    admin_note: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class BudgetIncreaseReview(BaseModel):
    """Admin review payload for a pending budget increase request."""

    decision: str = Field(..., description="APPROVED or REJECTED")
    admin_note: str | None = Field(default=None, max_length=500)
