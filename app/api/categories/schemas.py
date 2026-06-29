"""
app/api/categories/schemas.py

Pydantic V2 schemas for the SpendWise categories endpoints.

Schemas:
  CategoryCreate   — Body for POST /categories
  CategoryUpdate   — Body for PUT /categories/{id}
  CategoryResponse — Response for all category endpoints
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreate(BaseModel):
    """Request body for creating a new category (POST /categories).

    Attributes:
        name:        Category display name (1–100 characters, required).
        description: Optional longer description.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Groceries",
                "description": "Weekly grocery shopping and household supplies.",
            }
        }
    )

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Category display name.",
    )
    description: str | None = Field(
        default=None,
        description="Optional description of the category.",
    )


class CategoryUpdate(BaseModel):
    """Request body for updating a category (PUT /categories/{id}).

    All fields are optional — only provided fields are updated.

    Attributes:
        name:        New display name.
        description: New description.
        is_active:   Set False to soft-delete.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Food & Groceries",
                "description": "Updated description.",
            }
        }
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="New category name.",
    )
    description: str | None = Field(
        default=None,
        description="New description.",
    )
    is_active: bool | None = Field(
        default=None,
        description="Set False to soft-delete the category.",
    )


class CategoryResponse(BaseModel):
    """Full category record returned by all category endpoints.

    Attributes:
        id:          UUID primary key.
        user_id:     Owner's UUID.
        name:        Display name.
        description: Optional description.
        is_active:   Whether the category is active.
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "user_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "name": "Groceries",
                "description": "Weekly grocery shopping.",
                "is_active": True,
            }
        },
    )

    id: uuid.UUID = Field(..., description="Category unique identifier.")
    user_id: uuid.UUID = Field(..., description="Owner user's UUID.")
    name: str = Field(..., description="Category display name.")
    description: str | None = Field(default=None, description="Optional description.")
    is_active: bool = Field(..., description="Whether the category is active.")
