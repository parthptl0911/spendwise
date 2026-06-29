"""
app/models/base.py

SQLAlchemy declarative base and shared timestamp mixin for all SpendWise ORM models.

All models must:
  1. Inherit from Base (DeclarativeBase)
  2. Use TimestampMixin for created_at / updated_at if they need audit timestamps
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy declarative base class for all SpendWise ORM models.

    All model classes must inherit from this Base so that Alembic autogenerate
    can detect them and SQLAlchemy metadata is correctly populated.
    """


class TimestampMixin:
    """Mixin that adds `created_at` and `updated_at` audit columns to a model.

    `created_at` is set once on INSERT via server default (func.now()).
    `updated_at` is updated on every UPDATE via onupdate=func.now().

    Usage:
        class MyModel(Base, TimestampMixin):
            __tablename__ = "my_table"
            ...
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Timestamp when the record was first created (UTC).",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Timestamp when the record was last modified (UTC).",
    )
