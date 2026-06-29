"""
app/models/invitation.py

UserInvitation ORM model for SpendWise invitation-only registration.

Admins create invitation records. Each invitation contains a secure token
that expires after 72 hours. Once used, it cannot be reused.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.user import UserRole

if TYPE_CHECKING:
    from app.models.user import User


class UserInvitation(Base):
    """Invitation record for invitation-only user registration.

    Columns:
        id:                 UUID PK.
        email:              Invited email address.
        temporary_username: Suggested username (user may change it).
        role:               Role to assign to the new user.
        token:              Secure random token (UUID or secrets.token_urlsafe).
        expires_at:         Expiry timestamp (default: created_at + 72 hours).
        is_used:            True once the invited user completes registration.
        created_by:         FK to users.id — the Admin who created the invitation.
        created_at:         Timestamp of creation.
    """
    __tablename__ = "user_invitations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        doc="Unique identifier for this invitation.",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        doc="Email address of the invited user.",
    )
    temporary_username: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Suggested username; the invited user may change it during registration.",
    )
    role: Mapped[UserRole] = mapped_column(
        nullable=False,
        default=UserRole.USER,
        doc="Role that will be assigned when the user completes registration.",
    )
    token: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
        index=True,
        doc="Secure random token used in the invitation link.",
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        doc="UTC timestamp after which this invitation is no longer valid.",
    )
    is_used: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        doc="True once the invited user has completed registration.",
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        doc="FK to the Admin user who created this invitation.",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Timestamp when this invitation was created.",
    )

    # Relationship back to the creating admin
    creator: Mapped[User] = relationship(
        "User",
        foreign_keys=[created_by],
    )
