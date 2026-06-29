"""
app/services/user_service.py

User management service for SpendWise (Admin operations).

Handles CRUD operations on user accounts. These endpoints are restricted
to ADMIN role via require_admin dependency in the router.

Business rules:
  - get_by_id raises NotFoundException if user not found
  - delete_user permanently removes the record

Architecture: Service delegates all DB calls to user_repository.
              No ORM queries or session access in this layer.
"""
from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.users.schemas import UserUpdateRequest
from app.exceptions.exceptions import NotFoundException
from app.models.user import User
from app.repositories.user_repository import user_repository


class UserService:
    """Service for Admin-level user management operations.

    Delegates all database operations to user_repository.
    Contains no ORM queries or session interactions.
    """

    async def get_all(self, db: AsyncSession) -> list[User]:
        """Retrieve all users in the system.

        Args:
            db: The active async database session.

        Returns:
            List of all User records ordered by creation time.
        """
        return await user_repository.list_all(db)

    async def get_by_id(self, db: AsyncSession, user_id: uuid.UUID) -> User:
        """Retrieve a single user by UUID.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user to retrieve.

        Returns:
            The User ORM instance.

        Raises:
            NotFoundException: If no user with the given ID exists.
        """
        user = await user_repository.get_by_id(db, user_id)
        if user is None:
            raise NotFoundException(f"User with id '{user_id}' not found.")
        return user

    async def update_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        data: UserUpdateRequest,
    ) -> User:
        """Update an existing user's fields.

        Only non-None fields in the request are applied.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user to update.
            data:    The validated UserUpdateRequest payload.

        Returns:
            The updated User ORM instance.

        Raises:
            NotFoundException: If no user with the given ID exists.
        """
        user = await self.get_by_id(db, user_id)
        # Build a dict of only the fields that were explicitly provided
        updates = data.model_dump(exclude_none=True)
        if updates:
            user = await user_repository.update(db, user, **updates)
        return user

    async def delete_user(self, db: AsyncSession, user_id: uuid.UUID) -> None:
        """Permanently delete a user account.

        Args:
            db:      The active async database session.
            user_id: The UUID of the user to delete.

        Raises:
            NotFoundException: If no user with the given ID exists.
        """
        user = await self.get_by_id(db, user_id)
        await user_repository.delete(db, user)

    async def update_profile(
        self,
        db: AsyncSession,
        current_user: User,
        data: "ProfileUpdateRequest",  # type: ignore[name-defined]
    ) -> User:
        """Update the current user's own profile.

        Email cannot be changed. Allowed: username, full_name, password.

        Args:
            db:           Active async session.
            current_user: The authenticated user.
            data:         ProfileUpdateRequest payload.

        Returns:
            The updated User ORM instance.

        Raises:
            ConflictException: If the new username is already taken by another user.
        """
        from app.core.security import hash_password
        from app.exceptions.exceptions import ConflictException

        updates: dict = {}

        if data.username is not None and data.username != current_user.username:
            existing = await user_repository.get_by_username(db, data.username)
            if existing and existing.id != current_user.id:
                raise ConflictException(
                    message="This username is already taken.",
                    error_code="USER_ALREADY_EXISTS",
                )
            updates["username"] = data.username

        if data.full_name is not None:
            updates["full_name"] = data.full_name

        if data.password is not None:
            updates["password_hash"] = hash_password(data.password)

        if updates:
            current_user = await user_repository.update(db, current_user, **updates)
        return current_user

    async def get_login_history(
        self,
        db: AsyncSession,
        current_user: User,
    ) -> list:
        """Return login history records.

        Regular users see only their own history.
        Admins see all users' history (limited to 500 most recent).

        Args:
            db:           Active async session.
            current_user: The requesting user.

        Returns:
            List of LoginHistory ORM instances ordered by login_time desc.
        """
        from sqlalchemy import select

        from app.models.login_history import LoginHistory
        from app.models.user import UserRole

        if current_user.role == UserRole.ADMIN:
            result = await db.execute(
                select(LoginHistory)
                .order_by(LoginHistory.login_time.desc())
                .limit(500)
            )
        else:
            result = await db.execute(
                select(LoginHistory)
                .where(LoginHistory.user_id == current_user.id)
                .order_by(LoginHistory.login_time.desc())
                .limit(100)
            )
        return list(result.scalars().all())


# Module-level singleton
user_service = UserService()
