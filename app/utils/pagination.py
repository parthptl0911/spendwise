"""
app/utils/pagination.py

Pagination helper utilities for SpendWise list endpoints.

Provides functions for computing SQL OFFSET values and structuring
paginated query results.
"""
from __future__ import annotations


def get_offset(page: int, page_size: int) -> int:
    """Calculate the SQL OFFSET for a given page and page size.

    Args:
        page:      The current page number (1-indexed).
        page_size: The number of items per page.

    Returns:
        The zero-based row offset for the SQL query.

    Example:
        get_offset(page=3, page_size=20) → 40
    """
    return (page - 1) * page_size


def paginate(items: list, total: int, page: int, page_size: int) -> dict:
    """Build a pagination metadata dict for use with PaginatedResponse.

    Args:
        items:     The list of items on the current page.
        total:     Total number of matching records across all pages.
        page:      Current page number (1-indexed).
        page_size: Number of items per page.

    Returns:
        A dict with keys: items, total, page, page_size.
    """
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }
