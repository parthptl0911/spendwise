"""Initial schema — all SpendWise tables

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from __future__ import annotations

import uuid
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | None = None
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def upgrade() -> None:
    """Create all SpendWise tables and enum types."""

    # --- Enum types (PostgreSQL native enums) ---
    userrole = sa.Enum("USER", "MANAGER", "ADMIN", name="userrole")
    loginstatus = sa.Enum("SUCCESS", "FAILED", name="loginstatus")
    expensestatus = sa.Enum("PENDING_APPROVAL", "APPROVED", "REJECTED", "COMPLETED", name="expensestatus")
    recurringfrequency = sa.Enum("WEEKLY", "MONTHLY", name="recurringfrequency")
    approvalstatus = sa.Enum("PENDING", "APPROVED", "REJECTED", name="approvalstatus")

    # --- users ---
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", userrole, nullable=False, server_default="USER"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # --- login_history ---
    op.create_table(
        "login_history",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("login_time", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("device", sa.String(255), nullable=True),
        sa.Column("browser", sa.String(255), nullable=True),
        sa.Column("status", loginstatus, nullable=False),
    )
    op.create_index("ix_login_history_user_id", "login_history", ["user_id"])

    # --- categories ---
    op.create_table(
        "categories",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_categories_user_id", "categories", ["user_id"])

    # --- expenses ---
    op.create_table(
        "expenses",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(), sa.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("payment_method", sa.String(50), nullable=True),
        sa.Column("status", expensestatus, nullable=False),
        sa.Column("tag", sa.String(100), nullable=True),
        sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_expenses_user_id", "expenses", ["user_id"])
    op.create_index("ix_expenses_category_id", "expenses", ["category_id"])
    op.create_index("ix_expenses_expense_date", "expenses", ["expense_date"])
    op.create_index("ix_expenses_tag", "expenses", ["tag"])

    # --- budgets ---
    op.create_table(
        "budgets",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_id", sa.Uuid(), sa.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("monthly_limit", sa.Numeric(12, 2), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("spent_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("remaining_amount", sa.Numeric(12, 2), nullable=False),
        sa.UniqueConstraint("user_id", "category_id", "month", "year", name="uq_budget_period"),
    )
    op.create_index("ix_budgets_user_id", "budgets", ["user_id"])

    # --- recurring_expenses ---
    op.create_table(
        "recurring_expenses",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("expense_id", sa.Uuid(), sa.ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("frequency", recurringfrequency, nullable=False),
        sa.Column("next_run_date", sa.Date(), nullable=False),
        sa.Column("last_run_date", sa.Date(), nullable=True),
    )

    # --- approvals ---
    op.create_table(
        "approvals",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("expense_id", sa.Uuid(), sa.ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("approver_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", approvalstatus, nullable=False, server_default="PENDING"),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    """Drop all SpendWise tables and enum types in reverse dependency order."""
    op.drop_table("approvals")
    op.drop_table("recurring_expenses")
    op.drop_table("budgets")
    op.drop_table("expenses")
    op.drop_table("categories")
    op.drop_table("login_history")
    op.drop_table("users")

    # Drop PostgreSQL enum types
    sa.Enum(name="approvalstatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="recurringfrequency").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="expensestatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="loginstatus").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="userrole").drop(op.get_bind(), checkfirst=True)
