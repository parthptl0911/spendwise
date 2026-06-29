"""
app/schemas/common.py

Shared Pydantic V2 response schemas used across all SpendWise API modules.

Provides:
  - SuccessResponse: standard success envelope
  - ErrorResponse:   standard error envelope (never exposes internal details)
  - PaginatedResponse: generic paginated list wrapper
"""
from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class SuccessResponse(BaseModel):
    """Standard success response envelope.

    Returned by mutation endpoints (create, update, delete) that do not
    return a resource payload.

    Attributes:
        success: Always True for success responses.
        message: Human-readable confirmation message.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "message": "Operation completed successfully.",
            }
        }
    )

    success: bool = True
    message: str


class ErrorResponse(BaseModel):
    """Standard error response envelope.

    Used by all exception handlers. The client always receives this shape
    for every error condition — internal details (SQL errors, tracebacks)
    are never included.

    Attributes:
        success:    Always False for error responses.
        message:    Human-readable description of the error.
        error_code: Machine-readable error code for programmatic handling.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": False,
                "message": "Resource not found.",
                "error_code": "NOT_FOUND",
            }
        }
    )

    success: bool = False
    message: str
    error_code: str


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper.

    Used by list endpoints (GET /expenses, etc.) to return a page of items
    alongside pagination metadata.

    Attributes:
        items:     The list of items on the current page.
        total:     Total number of matching records across all pages.
        page:      Current page number (1-indexed).
        page_size: Number of items per page.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 0,
                "page": 1,
                "page_size": 20,
            }
        }
    )

    items: list[T]
    total: int
    page: int
    page_size: int
