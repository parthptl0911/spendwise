"""
app/models/approval.py

Approval ORM model and ApprovalStatus enum for SpendWise.

An Approval record is created automatically by the Expense_Service whenever
an expense amount exceeds 5000. Managers and Admins review pending approvals
via the /approvals endpoints.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.user import User


class ApprovalStatus(str, enum.Enum):
    """Lifecycle status of an approval record.

    PENDING  — Awaiting manager/admin review.
    APPROVED — Approved; linked expense status set to APPROVED.
    REJECTED — Rejected; rejection_reason required; expense status set to REJECTED.
    """
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Approval(Base):
    """Approval record for expenses that exceed the 5000 threshold.

    Created automatically by Expense_Service.create_expense() when
    amount > 5000. Managers and Admins update the status via
    Approval_Service.process_action().

    Business rules:
      - Rejection REQUIRES a non-empty rejection_reason.
      - On APPROVED: approved_at is set to the current UTC timestamp.
      - On REJECTED: rejection_reason is stored; approved_at remains NULL.

    Columns:
        id               — UUID PK, auto-generated.
        expense_id       — FK to expenses.id (unique: one approval per expense).
        approver_id      — FK to users.id; NULL until a manager/admin acts.
        status           — ApprovalStatus enum; default PENDING.
        rejection_reason — Text; required when status = REJECTED.
        approved_at      — Timestamp when the approval action was taken (nullable).
        created_at       — Server timestamp of record creation.
    """
    __tablename__ = "approvals"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this approval record.",
    )
    expense_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("expenses.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        doc="FK to the expense awaiting approval. One-to-one (unique constraint).",
    )
    approver_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        doc="FK to the manager/admin who acted on this approval; NULL until acted upon.",
    )
    status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus, name="approvalstatus"),
        nullable=False,
        default=ApprovalStatus.PENDING,
        doc="Current status of the approval request.",
    )
    rejection_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Reason for rejection; must be provided when status = REJECTED.",
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="UTC timestamp when the approval action was taken; NULL while PENDING.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="UTC timestamp when this approval record was created.",
    )

    # Relationships
    expense: Mapped[Expense] = relationship(
        "Expense",
        back_populates="approval",
    )
    approver: Mapped[User | None] = relationship(
        "User",
        foreign_keys=[approver_id],
    )
