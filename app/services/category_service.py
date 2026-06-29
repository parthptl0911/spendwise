"""
app/services/category_service.py

Category service for SpendWise.

Handles all business logic for category management:
  - Creating categories for authenticated users
  - Listing active categories
  - Fetching a single category with ownership enforcement
  - Updating category fields
  - Soft-deleting categories

Business rules enforced:
  - A user can only access their own categories.
  - Accessing a non-existent or foreign category raises NotFoundException.
  - Soft-delete sets is_active=False; hard delete is NOT supported.

Architecture: Service delegates all DB calls to category_repository.
              No ORM queries or session access in this layer.
"""
from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.categories.schemas import CategoryCreate, CategoryUpdate
from app.exceptions.exceptions import NotFoundException
from app.models.category import Category
from app.models.user import User
from app.repositories.category_repository import category_repository


class CategoryService:
    """Service for category management business logic.

    Delegates all database operations to category_repository.
    Contains no ORM queries or session interactions.
    """

    async def create_category(
        self,
        db: AsyncSession,
        user: User,
        data: CategoryCreate,
    ) -> Category:
        """Create a new category for the authenticated user.

        Args:
            db:   The active async database session.
            user: The currently authenticated user (owner).
            data: The validated CategoryCreate payload.

        Returns:
            The newly created Category ORM instance.
        """
        return await category_repository.create(
            db,
            user_id=user.id,
            name=data.name,
            description=data.description,
        )

    async def get_categories(
        self, db: AsyncSession, user: User
    ) -> list[Category]:
        """Retrieve all active categories belonging to the user.

        Args:
            db:   The active async database session.
            user: The currently authenticated user.

        Returns:
            A list of active Category records owned by the user.
        """
        return await category_repository.list_active_by_user(db, user.id)

    async def get_category(
        self,
        db: AsyncSession,
        user: User,
        category_id: uuid.UUID,
    ) -> Category:
        """Retrieve a single category, enforcing ownership.

        Returns 404 (not 403) when the category doesn't exist or belongs
        to another user — to avoid leaking resource existence.

        Args:
            db:          The active async database session.
            user:        The currently authenticated user.
            category_id: The UUID of the category to retrieve.

        Returns:
            The Category ORM instance.

        Raises:
            NotFoundException: If the category doesn't exist or isn't owned by the user.
        """
        category = await category_repository.get_by_id(db, category_id)
        if category is None or category.user_id != user.id or not category.is_active:
            raise NotFoundException(
                f"Category '{category_id}' not found."
            )
        return category

    async def update_category(
        self,
        db: AsyncSession,
        user: User,
        category_id: uuid.UUID,
        data: CategoryUpdate,
    ) -> Category:
        """Update a category's fields (ownership enforced).

        Only non-None fields in the request are applied.

        Args:
            db:          The active async database session.
            user:        The currently authenticated user.
            category_id: The UUID of the category to update.
            data:        The validated CategoryUpdate payload.

        Returns:
            The updated Category ORM instance.

        Raises:
            NotFoundException: If the category doesn't exist or isn't owned by the user.
        """
        category = await self.get_category(db, user, category_id)
        updates = data.model_dump(exclude_none=True)
        if updates:
            category = await category_repository.update(db, category, **updates)
        return category

    async def delete_category(
        self,
        db: AsyncSession,
        user: User,
        category_id: uuid.UUID,
    ) -> Category:
        """Soft-delete a category (sets is_active=False).

        Args:
            db:          The active async database session.
            user:        The currently authenticated user.
            category_id: The UUID of the category to delete.

        Returns:
            The updated Category instance (is_active=False).

        Raises:
            NotFoundException: If the category doesn't exist or isn't owned by the user.
        """
        category = await self.get_category(db, user, category_id)
        return await category_repository.soft_delete(db, category)


# Module-level singleton
category_service = CategoryService()
