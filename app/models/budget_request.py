"""
app/models/budget_request.py

Represents a request from a user to increase an existing monthly budget.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.budget import Budget
    from app.models.user import User


class BudgetIncreaseStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class BudgetIncreaseRequest(Base, TimestampMixin):
    """A user request to increase a monthly budget for a specific category."""

    __tablename__ = "budget_increase_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for the request.",
    )
    budget_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("budgets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Budget that the user wants to increase.",
    )
    requested_by_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="User who requested the increase.",
    )
    requested_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        doc="Requested new monthly budget limit.",
    )
    reason: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        doc="Reason for requesting a larger budget.",
    )
    status: Mapped[BudgetIncreaseStatus] = mapped_column(
        Enum(BudgetIncreaseStatus, name="budgetincreasestatus"),
        nullable=False,
        default=BudgetIncreaseStatus.PENDING,
        doc="Current review status.",
    )
    admin_note: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        doc="Optional admin note after review.",
    )
    reviewed_by_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Admin who reviewed the request.",
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Timestamp when the request was reviewed.",
    )

    budget: Mapped[Budget] = relationship("Budget", back_populates="increase_requests")
    requested_by: Mapped[User] = relationship(
        "User",
        foreign_keys=[requested_by_id],
        back_populates="budget_increase_requests",
    )
    reviewed_by: Mapped[User | None] = relationship(
        "User",
        foreign_keys=[reviewed_by_id],
        back_populates="reviewed_budget_requests",
    )
