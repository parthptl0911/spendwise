"""
app/repositories/category_repository.py

Category repository for SpendWise.

Responsible for all database operations on the Category model.
No business logic lives here — only ORM queries and CRUD.

All methods are async and use AsyncSession exclusively.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category


class CategoryRepository:
    """Repository for Category database operations.

    All methods accept an AsyncSession as their first argument.
    The session lifecycle is managed by get_db().
    """

    async def create(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        name: str,
        description: str | None = None,
    ) -> Category:
        """Create and persist a new Category record.

        Args:
            db:          The active async database session.
            user_id:     The UUID of the owning user.
            name:        The category display name.
            description: Optional description text.

        Returns:
            The newly created and refreshed Category instance.
        """
        category = Category(
            user_id=user_id,
            name=name,
            description=description,
            is_active=True,
        )
        db.add(category)
        await db.flush()
        await db.refresh(category)
        return category

    async def get_by_id(
        self, db: AsyncSession, category_id: uuid.UUID
    ) -> Category | None:
        """Fetch a category by its UUID primary key.

        Args:
            db:          The active async database session.
            category_id: The UUID to look up.

        Returns:
            The Category instance if found, or None.
        """
        result = await db.execute(
            select(Category).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()

    async def list_active_by_user(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> list[Category]:
        """Fetch all active categories belonging to a specific user.

        Only returns categories where is_active=True (soft-deleted
        categories are excluded).

        Args:
            db:      The active async database session.
            user_id: The UUID of the owning user.

        Returns:
            A list of active Category records for the user.
        """
        result = await db.execute(
            select(Category)
            .where(Category.user_id == user_id, Category.is_active == True)  # noqa: E712
            .order_by(Category.name)
        )
        return list(result.scalars().all())

    async def update(
        self,
        db: AsyncSession,
        category: Category,
        **kwargs: Any,
    ) -> Category:
        """Update fields on an existing Category record.

        Only the fields provided in kwargs are modified.

        Args:
            db:       The active async database session.
            category: The Category ORM instance to update.
            kwargs:   Field name → new value mappings.

        Returns:
            The updated and refreshed Category instance.
        """
        for field, value in kwargs.items():
            setattr(category, field, value)
        db.add(category)
        await db.flush()
        await db.refresh(category)
        return category

    async def soft_delete(
        self, db: AsyncSession, category: Category
    ) -> Category:
        """Soft-delete a category by setting is_active=False.

        Historical expense records linked to this category remain intact.

        Args:
            db:       The active async database session.
            category: The Category ORM instance to soft-delete.

        Returns:
            The updated Category instance (is_active=False).
        """
        category.is_active = False
        db.add(category)
        await db.flush()
        await db.refresh(category)
        return category


# Module-level singleton
category_repository = CategoryRepository()
