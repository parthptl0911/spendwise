"""
app/api/reports/router.py

Reports API router for SpendWise.

Endpoints:
  GET /reports        — Analytics summary (MANAGER/ADMIN only)
  GET /reports/export — CSV download (MANAGER/ADMIN only)

All endpoints require MANAGER or ADMIN role.
No business logic here.
"""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.reports.schemas import ReportFilters, ReportResponse
from app.database.session import get_db
from app.dependencies.auth import require_manager
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.services.report_service import report_service

router = APIRouter()


@router.get(
    "",
    response_model=ReportResponse,
    summary="Get expense analytics",
    description=(
        "Retrieve aggregated expense analytics with optional filters. "
        "Returns total amounts, transaction counts, and breakdowns by "
        "category, user, and month. Requires MANAGER or ADMIN role."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
    },
)
async def get_reports(
    username: str | None = Query(default=None, description="Filter by username."),
    category_id: uuid.UUID | None = Query(default=None, description="Filter by category UUID."),
    start_date: str | None = Query(default=None, description="Start date (YYYY-MM-DD)."),
    end_date: str | None = Query(default=None, description="End date (YYYY-MM-DD)."),
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """Return analytics summary for expenses matching the filters."""
    filters = ReportFilters(
        username=username,
        category_id=category_id,
        start_date=date.fromisoformat(start_date) if start_date else None,
        end_date=date.fromisoformat(end_date) if end_date else None,
    )
    return await report_service.get_analytics(db, filters)


@router.get(
    "/export",
    summary="Export expenses as CSV",
    description=(
        "Download all expenses matching the optional filters as a CSV file. "
        "Returns a StreamingResponse with Content-Disposition: attachment. "
        "Requires MANAGER or ADMIN role."
    ),
    responses={
        200: {
            "content": {"text/csv": {}},
            "description": "CSV file download",
        },
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
    },
)
async def export_csv(
    username: str | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Return a downloadable CSV of matching expenses."""
    filters = ReportFilters(
        username=username,
        category_id=category_id,
        start_date=date.fromisoformat(start_date) if start_date else None,
        end_date=date.fromisoformat(end_date) if end_date else None,
    )
    return await report_service.export_csv(db, filters)
