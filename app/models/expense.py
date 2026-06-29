"""
app/models/expense.py

Expense ORM model and ExpenseStatus enum for SpendWise.

An Expense represents a single spending event by a user. The status field
drives the approval workflow: expenses > 5000 are set to PENDING_APPROVAL
and require manager/admin approval before being marked APPROVED or REJECTED.
"""
from __future__ import annotations

import enum
import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.category import Category
    from app.models.approval import Approval
    from app.models.recurring_expense import RecurringExpense


class ExpenseStatus(str, enum.Enum):
    """Lifecycle status of an expense.

    PENDING_APPROVAL — Amount exceeds threshold; awaiting manager/admin review.
    APPROVED         — Approved by a manager or admin.
    REJECTED         — Rejected by a manager or admin (rejection_reason required).
    COMPLETED        — Normal expense (amount ≤ threshold); no approval needed.
    """
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"


class Expense(Base, TimestampMixin):
    """Tracks an individual spending event by a user.

    The Expense_Service sets the initial status based on amount:
      - amount > 5000  → PENDING_APPROVAL (creates an Approval record)
      - amount ≤ 5000  → COMPLETED

    Columns:
        id             — UUID PK, auto-generated.
        user_id        — FK to users.id.
        category_id    — FK to categories.id.
        title          — Short description (max 255 chars).
        description    — Optional longer description.
        amount         — Decimal amount (12 digits, 2 decimal places).
        expense_date   — Date of the spending event.
        payment_method — Optional payment method (e.g., UPI, Cash, Card).
        status         — ExpenseStatus enum (drives approval workflow).
        tag            — Optional free-text tag for custom grouping.
        is_recurring   — Whether this expense has a recurring schedule.
        created_at     — From TimestampMixin.
        updated_at     — From TimestampMixin.
    """
    __tablename__ = "expenses"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this expense.",
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="FK to the user who created this expense.",
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        doc="FK to the category this expense belongs to.",
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Short descriptive title for the expense.",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Optional detailed description of the expense.",
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Monetary amount (positive, max 2 decimal places).",
    )
    expense_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        doc="Date on which the spending occurred.",
    )
    payment_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        doc="Payment method used (e.g., UPI, Cash, Credit Card).",
    )
    status: Mapped[ExpenseStatus] = mapped_column(
        Enum(ExpenseStatus, name="expensestatus"),
        nullable=False,
        doc="Current lifecycle status of the expense.",
    )
    tag: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        doc="Optional free-text tag for custom filtering/grouping.",
    )
    is_recurring: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        doc="True if this expense has an associated RecurringExpense schedule.",
    )

    # Relationships
    user: Mapped[User] = relationship("User", back_populates="expenses")
    category: Mapped[Category] = relationship("Category", back_populates="expenses")
    approval: Mapped[Approval | None] = relationship(
        "Approval",
        back_populates="expense",
        uselist=False,
        cascade="all, delete-orphan",
    )
    recurring_config: Mapped[RecurringExpense | None] = relationship(
        "RecurringExpense",
        back_populates="expense",
        uselist=False,
        cascade="all, delete-orphan",
    )
