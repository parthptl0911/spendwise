"""
app/models/login_history.py

LoginHistory ORM model and LoginStatus enum for SpendWise.

Records every authentication attempt (success or failure) for security
auditing and monitoring. Stored independently of the session so that
failed login attempts are always persisted.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class LoginStatus(str, enum.Enum):
    """Outcome status of a login attempt.

    SUCCESS — credentials were valid and the user authenticated successfully.
    FAILED  — credentials were invalid, user not found, or account inactive.
    """
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class LoginHistory(Base):
    """Audit record for every login attempt.

    One record is persisted per login request regardless of outcome.
    Provides an audit trail for security monitoring and intrusion detection.

    Columns:
        id         — UUID primary key, auto-generated.
        user_id    — FK to users.id; nullable for failed attempts on unknown usernames.
        login_time — Server timestamp of the attempt.
        ip_address — Client IP address (IPv4 or IPv6, max 45 chars).
        device     — User-agent device description.
        browser    — User-agent browser description.
        status     — LoginStatus enum: SUCCESS or FAILED.
    """
    __tablename__ = "login_history"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this login attempt record.",
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="FK to the user who attempted to log in; NULL if username not found.",
    )
    login_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Server-side timestamp of the login attempt (UTC).",
    )
    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True,
        doc="Client IP address (IPv4 max 15 chars, IPv6 max 45 chars).",
    )
    device: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Device information parsed from the User-Agent header.",
    )
    browser: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        doc="Browser information parsed from the User-Agent header.",
    )
    status: Mapped[LoginStatus] = mapped_column(
        Enum(LoginStatus, name="loginstatus"),
        nullable=False,
        doc="Outcome of the login attempt.",
    )

    # Relationship back to User (nullable because user may not exist)
    user: Mapped[User | None] = relationship(
        "User",
        back_populates="login_history",
    )
