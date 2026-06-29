"""
app/models/user.py

User ORM model and UserRole enum for SpendWise.

Represents an authenticated system user with role-based access control.
Users can have one of three roles: USER, MANAGER, or ADMIN.
"""
from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.budget_request import BudgetIncreaseRequest
    from app.models.login_history import LoginHistory
    from app.models.category import Category
    from app.models.expense import Expense
    from app.models.budget import Budget


class UserRole(str, enum.Enum):
    """Enumeration of user roles for role-based access control.

    USER    — Can create expenses and view their own data.
    MANAGER — Can approve/reject expenses and view reports.
    ADMIN   — Full system access.
    """
    USER = "USER"
    MANAGER = "MANAGER"
    ADMIN = "ADMIN"


class User(Base, TimestampMixin):
    """Represents an authenticated system user.

    Columns:
        id            — UUID primary key, auto-generated.
        username      — Unique display name (max 50 chars), indexed.
        email         — Unique email address, indexed.
        password_hash — bcrypt hash of the user's password (never stored plaintext).
        role          — UserRole enum, default USER.
        is_active     — Boolean flag; inactive users cannot log in.
        created_at    — Timestamp of record creation (from TimestampMixin).
        updated_at    — Timestamp of last modification (from TimestampMixin).
    """
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for the user.",
    )
    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        doc="Unique username for login and display.",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        doc="Unique email address.",
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="bcrypt hash of the user's password. Never stored or returned in plaintext.",
    )
    full_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Optional display full name of the user.",
    )
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="userrole"),
        nullable=False,
        default=UserRole.USER,
        doc="Role governing what actions this user may perform.",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        doc="Whether the user account is active. Inactive users cannot authenticate.",
    )

    # Relationships (lazy-loaded by default; use selectinload in queries)
    login_history: Mapped[list[LoginHistory]] = relationship(
        "LoginHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    categories: Mapped[list[Category]] = relationship(
        "Category",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    expenses: Mapped[list[Expense]] = relationship(
        "Expense",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    budgets: Mapped[list[Budget]] = relationship(
        "Budget",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    budget_increase_requests: Mapped[list[BudgetIncreaseRequest]] = relationship(
        "BudgetIncreaseRequest",
        foreign_keys="BudgetIncreaseRequest.requested_by_id",
        back_populates="requested_by",
        cascade="all, delete-orphan",
    )
    reviewed_budget_requests: Mapped[list[BudgetIncreaseRequest]] = relationship(
        "BudgetIncreaseRequest",
        foreign_keys="BudgetIncreaseRequest.reviewed_by_id",
        back_populates="reviewed_by",
        cascade="all, delete-orphan",
    )
