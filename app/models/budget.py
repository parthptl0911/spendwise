"""
app/models/budget.py

Budget ORM model for SpendWise.

Represents a monthly spending limit for a user in a specific category.
The Budget_Service enforces that spent_amount + new_expense ≤ monthly_limit.
A UniqueConstraint prevents duplicate budgets for the same user/category/month/year.
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.budget_request import BudgetIncreaseRequest
    from app.models.user import User
    from app.models.category import Category


class Budget(Base):
    """Monthly spending limit for a user in a specific category.

    The Budget_Service uses validate_budget() to check before persisting any
    expense. If spent_amount + new_amount > monthly_limit, BudgetExceededException
    is raised (HTTP 400).

    Columns:
        id               — UUID PK, auto-generated.
        user_id          — FK to users.id.
        category_id      — FK to categories.id.
        monthly_limit    — Maximum allowed spending for the month.
        month            — Calendar month (1–12).
        year             — Calendar year (e.g., 2024).
        spent_amount     — Running total of approved expenses this period.
        remaining_amount — monthly_limit − spent_amount (maintained by Budget_Service).

    Constraints:
        uq_budget_period — One budget per user/category/month/year combination.
    """
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "category_id",
            "month",
            "year",
            name="uq_budget_period",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this budget record.",
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="FK to the user this budget belongs to.",
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=False,
        doc="FK to the category this budget applies to.",
    )
    monthly_limit: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Maximum allowed spend for this category in the given month/year.",
    )
    month: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Calendar month (1 = January, 12 = December).",
    )
    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Calendar year (e.g., 2024).",
    )
    spent_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
        doc="Running total of expenses posted against this budget period.",
    )
    remaining_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Available balance: monthly_limit − spent_amount. Maintained by Budget_Service.",
    )
    is_combined: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        doc="Whether this budget is treated as a combined/shared budget.",
    )

    # Relationships
    user: Mapped[User] = relationship("User", back_populates="budgets")
    category: Mapped[Category] = relationship("Category", back_populates="budgets")
    increase_requests: Mapped[list[BudgetIncreaseRequest]] = relationship(
        "BudgetIncreaseRequest",
        back_populates="budget",
        cascade="all, delete-orphan",
    )

    @property
    def is_low_budget(self) -> bool:
        """True when remaining balance is at or below 20% of the monthly limit."""
        threshold = self.monthly_limit * Decimal("0.20")
        return self.remaining_amount <= threshold

    @property
    def warning_message(self) -> str | None:
        """Return a human-readable warning for low or exhausted budgets."""
        if self.remaining_amount <= 0:
            return "Budget exhausted. Request an increase from admin."
        if self.is_low_budget:
            return "Budget is running low. Consider requesting an increase."
        return None
