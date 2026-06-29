"""
app/api/categories/router.py

Categories API router for SpendWise.

Endpoints:
  POST   /categories       — Create a new category
  GET    /categories       — List active categories for the current user
  GET    /categories/{id}  — Get a specific category
  PUT    /categories/{id}  — Update a category
  DELETE /categories/{id}  — Soft-delete a category

All endpoints require authentication. No business logic in this router.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.categories.schemas import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.common import ErrorResponse, SuccessResponse
from app.services.category_service import category_service

router = APIRouter()


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a category",
    description=(
        "Create a new expense category owned by the authenticated user. "
        "Category names must be 1–100 characters."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_category(
    data: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Create a new category for the current user."""
    category = await category_service.create_category(db, current_user, data)
    return CategoryResponse.model_validate(category)


@router.get(
    "",
    response_model=list[CategoryResponse],
    status_code=status.HTTP_200_OK,
    summary="List categories",
    description="Retrieve all active categories belonging to the authenticated user.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def list_categories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CategoryResponse]:
    """Return all active categories for the current user."""
    categories = await category_service.get_categories(db, current_user)
    return [CategoryResponse.model_validate(c) for c in categories]


@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get category by ID",
    description=(
        "Retrieve a specific category by UUID. "
        "Returns 404 if the category does not exist or belongs to another user."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Category not found (NOT_FOUND)"},
    },
)
async def get_category(
    category_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Return a single category by UUID."""
    category = await category_service.get_category(db, current_user, category_id)
    return CategoryResponse.model_validate(category)


@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a category",
    description=(
        "Update one or more fields on a category. All fields are optional. "
        "Returns 404 if the category does not exist or belongs to another user."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Category not found (NOT_FOUND)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def update_category(
    category_id: uuid.UUID,
    data: CategoryUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    """Update a category's fields."""
    category = await category_service.update_category(
        db, current_user, category_id, data
    )
    return CategoryResponse.model_validate(category)


@router.delete(
    "/{category_id}",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a category",
    description=(
        "Soft-delete a category by setting is_active=False. "
        "Existing expenses linked to this category are preserved. "
        "Returns 404 if the category does not exist or belongs to another user."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Category not found (NOT_FOUND)"},
    },
)
async def delete_category(
    category_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """Soft-delete a category."""
    await category_service.delete_category(db, current_user, category_id)
    return SuccessResponse(message="Category deleted successfully.")
