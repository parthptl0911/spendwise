"""
app/schemas/pagination.py

Pagination query parameter schema for SpendWise list endpoints.
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class PaginationParams(BaseModel):
    """Query parameters for paginated list endpoints.

    Injected as a Depends() in routers to extract page/page_size from
    the query string.

    Attributes:
        page:      Current page number (minimum 1).
        page_size: Number of items per page (1–100, default 20).
    """

    page: int = Field(default=1, ge=1, description="Page number (1-indexed).")
    page_size: int = Field(
        default=20, ge=1, le=100, description="Items per page (max 100)."
    )
