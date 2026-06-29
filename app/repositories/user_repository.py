"""
app/repositories/user_repository.py

User repository for SpendWise.

Responsible for all database operations related to the User and LoginHistory models.
No business logic lives here — only ORM queries.

All methods are async and use AsyncSession exclusively.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.login_history import LoginHistory, LoginStatus
from app.models.user import User, UserRole


class UserRepository:
    """Repository for User and LoginHistory database operations.

    All methods accept an AsyncSession as their first argument.
    The session lifecycle (commit/rollback/close) is managed by get_db().
    """

    async def get_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> User | None:
        """Fetch a user by their UUID primary key.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user to look up.

        Returns:
            The User instance if found, or None if not found.
        """
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, db: AsyncSession, email: str) -> User | None:
        """Fetch a user by their email address.

        Args:
            db:    The active async database session.
            email: The email address to search for (case-insensitive comparison
                   is handled at the application layer, not here).

        Returns:
            The User instance if found, or None.
        """
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_username(self, db: AsyncSession, username: str) -> User | None:
        """Fetch a user by their username.

        Args:
            db:       The active async database session.
            username: The username to search for.

        Returns:
            The User instance if found, or None.
        """
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def create(
        self,
        db: AsyncSession,
        username: str,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.USER,
    ) -> User:
        """Create and persist a new User record.

        Args:
            db:            The active async database session.
            username:      The unique username.
            email:         The unique email address.
            password_hash: The bcrypt-hashed password (never plaintext).
            role:          The user's role; defaults to UserRole.USER.

        Returns:
            The newly created and refreshed User instance.
        """
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role,
            is_active=True,
        )
        db.add(user)
        await db.flush()   # Assign id without committing the transaction
        await db.refresh(user)
        return user

    async def update(
        self,
        db: AsyncSession,
        user: User,
        **kwargs: Any,
    ) -> User:
        """Update fields on an existing User record.

        Only the fields provided in kwargs are modified.
        The caller is responsible for providing valid field names.

        Args:
            db:     The active async database session.
            user:   The User ORM instance to update.
            kwargs: Field name → new value mappings (e.g., is_active=False).

        Returns:
            The updated and refreshed User instance.
        """
        for field, value in kwargs.items():
            setattr(user, field, value)
        db.add(user)
        await db.flush()
        await db.refresh(user)
        return user

    async def list_all(self, db: AsyncSession) -> list[User]:
        """Retrieve all users in the system (Admin use only).

        Args:
            db: The active async database session.

        Returns:
            A list of all User records, ordered by creation time.
        """
        result = await db.execute(select(User).order_by(User.created_at))
        return list(result.scalars().all())

    async def delete(self, db: AsyncSession, user: User) -> None:
        """Permanently delete a user record.

        Args:
            db:   The active async database session.
            user: The User ORM instance to delete.
        """
        await db.delete(user)
        await db.flush()

    # -------------------------------------------------------------------------
    # LoginHistory operations
    # -------------------------------------------------------------------------

    async def create_login_history(
        self,
        db: AsyncSession,
        user_id: uuid.UUID | None,
        status: LoginStatus,
        ip_address: str | None = None,
        device: str | None = None,
        browser: str | None = None,
    ) -> LoginHistory:
        """Persist a login attempt record.

        Called on every authentication attempt — both successes and failures.
        user_id may be None if the username did not match any account.

        Args:
            db:         The active async database session.
            user_id:    UUID of the user who attempted to log in; None if unknown.
            status:     LoginStatus.SUCCESS or LoginStatus.FAILED.
            ip_address: Client's IP address from the request.
            device:     Device info parsed from the User-Agent header.
            browser:    Browser info parsed from the User-Agent header.

        Returns:
            The newly created LoginHistory instance.
        """
        record = LoginHistory(
            user_id=user_id,
            status=status,
            ip_address=ip_address,
            device=device,
            browser=browser,
        )
        db.add(record)
        await db.flush()
        await db.refresh(record)
        return record


# Module-level singleton instance for use across the application
user_repository = UserRepository()
