"""
app/api/recurring/schemas.py

Pydantic V2 schemas for recurring expense management.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.recurring_expense import RecurringFrequency


class RecurringExpenseCreate(BaseModel):
    """Request body for creating a recurring schedule (POST /recurring-expenses).

    Attributes:
        expense_id:  UUID of the expense to make recurring (must exist, no duplicate).
        frequency:   DAILY, WEEKLY, MONTHLY, or YEARLY.
        start_date:  Date from which scheduling begins (required).
        end_date:    Optional end date; must be after start_date.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "expense_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "frequency": "MONTHLY",
                "start_date": "2024-01-15",
                "end_date": None,
            }
        }
    )

    expense_id: uuid.UUID = Field(..., description="UUID of the expense to schedule.")
    frequency: RecurringFrequency = Field(..., description="How often to repeat.")
    start_date: date = Field(..., description="First date of the schedule.")
    end_date: date | None = Field(
        default=None, description="Last date to generate occurrences (optional)."
    )

    @model_validator(mode="after")
    def validate_dates(self) -> "RecurringExpenseCreate":
        """Ensure end_date is after start_date when provided."""
        if self.end_date is not None and self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date.")
        return self


class RecurringExpenseUpdate(BaseModel):
    """Request body for updating a recurring schedule (PUT /recurring-expenses/{id}).

    All fields optional.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"frequency": "WEEKLY", "end_date": "2024-12-31"}
        }
    )

    frequency: RecurringFrequency | None = None
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "RecurringExpenseUpdate":
        """Ensure end_date is after start_date when both are provided."""
        if (
            self.end_date is not None
            and self.start_date is not None
            and self.end_date <= self.start_date
        ):
            raise ValueError("end_date must be after start_date.")
        return self


class RecurringExpenseResponse(BaseModel):
    """Full recurring expense schedule returned by all recurring endpoints."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "expense_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "frequency": "MONTHLY",
                "start_date": "2024-01-15",
                "end_date": None,
                "next_run_date": "2024-02-15",
                "last_run_date": None,
                "is_active": True,
                "created_at": "2024-01-15T10:30:00Z",
                "updated_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID
    expense_id: uuid.UUID
    frequency: RecurringFrequency
    start_date: date
    end_date: date | None
    next_run_date: date
    last_run_date: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
