"""
app/models/category.py

Category ORM model for SpendWise.

Users create categories to organize their expenses (e.g., Food, Transport,
Entertainment). Categories can be soft-deleted by setting is_active=False.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.expense import Expense
    from app.models.budget import Budget


class Category(Base):
    """User-defined expense category for organizing spending.

    Categories are owned by a specific user. They can be soft-deleted
    (is_active=False) so historical expense records remain valid.

    Columns:
        id          — UUID primary key, auto-generated.
        user_id     — FK to users.id; the owner of this category.
        name        — Category name, max 100 chars.
        description — Optional text description.
        is_active   — Soft-delete flag; inactive categories are hidden from listings.
    """
    __tablename__ = "categories"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this category.",
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="FK to the user who owns this category.",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        doc="Display name for the category (e.g., 'Groceries', 'Transport').",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Optional longer description of the category.",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Soft-delete flag; False means the category has been deleted by the user.",
    )

    # Relationships
    user: Mapped[User] = relationship(
        "User",
        back_populates="categories",
    )
    expenses: Mapped[list[Expense]] = relationship(
        "Expense",
        back_populates="category",
    )
    budgets: Mapped[list[Budget]] = relationship(
        "Budget",
        back_populates="category",
    )
