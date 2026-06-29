"""Add user_invitations table, full_name column, extend recurring_expenses

Revision ID: 0002
Revises: 0001
Create Date: 2024-01-01 00:00:00.000000
"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    1. Add full_name column to users.
    2. Extend recurringfrequency enum with DAILY and YEARLY.
    3. Add new columns to recurring_expenses (start_date, end_date, is_active, timestamps).
    4. Create user_invitations table.
    """

    # 1. Add full_name to users (nullable — backward compatible)
    op.add_column(
        "users",
        sa.Column("full_name", sa.String(255), nullable=True),
    )

    # 2. Extend the recurringfrequency enum — PostgreSQL requires recreating it
    # Use raw SQL to add new values (PostgreSQL ALTER TYPE ... ADD VALUE)
    op.execute("ALTER TYPE recurringfrequency ADD VALUE IF NOT EXISTS 'DAILY'")
    op.execute("ALTER TYPE recurringfrequency ADD VALUE IF NOT EXISTS 'YEARLY'")

    # 3. Add new columns to recurring_expenses
    op.add_column(
        "recurring_expenses",
        sa.Column("start_date", sa.Date(), nullable=True),  # will set NOT NULL after backfill
    )
    op.add_column(
        "recurring_expenses",
        sa.Column("end_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "recurring_expenses",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )
    op.add_column(
        "recurring_expenses",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "recurring_expenses",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    # Backfill start_date = next_run_date for existing rows, then set NOT NULL
    op.execute(
        "UPDATE recurring_expenses SET start_date = next_run_date WHERE start_date IS NULL"
    )
    op.alter_column("recurring_expenses", "start_date", nullable=False)

    # 4. Create user_invitations table
    # Use existing userrole enum via raw SQL column (type already exists from 0001)
    op.create_table(
        "user_invitations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("temporary_username", sa.String(50), nullable=False),
        sa.Column("token", sa.String(128), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_used", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    # Add role column using existing userrole enum type via raw SQL
    op.execute(
        "ALTER TABLE user_invitations "
        "ADD COLUMN role userrole NOT NULL DEFAULT 'USER'"
    )
    op.create_index("ix_user_invitations_email", "user_invitations", ["email"])
    op.create_index("ix_user_invitations_token", "user_invitations", ["token"])


def downgrade() -> None:
    """Reverse all changes from upgrade."""
    op.drop_table("user_invitations")
    op.drop_column("recurring_expenses", "updated_at")
    op.drop_column("recurring_expenses", "created_at")
    op.drop_column("recurring_expenses", "is_active")
    op.drop_column("recurring_expenses", "end_date")
    op.drop_column("recurring_expenses", "start_date")
    op.drop_column("users", "full_name")
    # Note: PostgreSQL does not support removing enum values; enum stays extended
