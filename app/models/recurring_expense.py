"""
app/models/recurring_expense.py

RecurringExpense ORM model and RecurringFrequency enum for SpendWise.

Enhanced to support DAILY, WEEKLY, MONTHLY, YEARLY frequencies plus
start_date, end_date, is_active, and audit timestamps.

Backward-compatible: existing WEEKLY/MONTHLY values are preserved.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.expense import Expense


class RecurringFrequency(str, enum.Enum):
    """How often a recurring expense repeats.

    DAILY   — Every calendar day.
    WEEKLY  — Every 7 days.
    MONTHLY — Same date each calendar month.
    YEARLY  — Same date each calendar year.
    """
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    YEARLY = "YEARLY"


class RecurringExpense(Base):
    """Scheduling configuration for automatically generated recurring expenses.

    One-to-one relationship with Expense (expense_id is UNIQUE).
    Inactive schedules (is_active=False) are skipped during processing.
    Expired schedules (end_date < today) stop automatically.

    Columns:
        id            — UUID PK, auto-generated.
        expense_id    — FK to expenses.id (unique: one schedule per expense).
        frequency     — RecurringFrequency enum.
        start_date    — Date from which the schedule is active.
        end_date      — Optional date after which no more occurrences are generated.
        next_run_date — Date on which the next occurrence should be generated.
        last_run_date — Date of the most recent generated occurrence (nullable).
        is_active     — Whether this schedule is currently enabled.
        created_at    — Timestamp of record creation.
        updated_at    — Timestamp of last modification.
    """
    __tablename__ = "recurring_expenses"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this recurring schedule.",
    )
    expense_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        doc="FK to the parent expense. One-to-one (unique constraint).",
    )
    frequency: Mapped[RecurringFrequency] = mapped_column(
        Enum(RecurringFrequency, name="recurringfrequency"),
        nullable=False,
        doc="How often the expense recurs.",
    )
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        doc="Date from which this schedule begins generating occurrences.",
    )
    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        doc="Date after which no more occurrences are generated; NULL means no end.",
    )
    next_run_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        doc="Date on which the next occurrence should be generated.",
    )
    last_run_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        doc="Date of the last generated occurrence; NULL before first run.",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="When False, this schedule is paused and generates no new occurrences.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Timestamp when this schedule was created.",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Timestamp when this schedule was last modified.",
    )

    # Relationship back to the parent expense
    expense: Mapped[Expense] = relationship(
        "Expense",
        back_populates="recurring_config",
        lazy="selectin",
    )
