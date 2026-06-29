"""
app/api/recurring/router.py

Recurring expense API router for SpendWise.

Endpoints:
  POST   /recurring-expenses                    — Create a recurring schedule
  GET    /recurring-expenses                    — List all schedules
  GET    /recurring-expenses/{id}               — Get a schedule by ID
  PUT    /recurring-expenses/{id}               — Update a schedule
  DELETE /recurring-expenses/{id}               — Delete a schedule
  PATCH  /recurring-expenses/{id}/enable        — Enable a paused schedule
  PATCH  /recurring-expenses/{id}/disable       — Disable (pause) a schedule
  POST   /recurring-expenses/process            — Manually trigger processing (Admin)

All endpoints require authentication.
"""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.recurring.schemas import (
    RecurringExpenseCreate,
    RecurringExpenseResponse,
    RecurringExpenseUpdate,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.common import ErrorResponse, SuccessResponse
from app.services.recurring_service import recurring_service

router = APIRouter()


@router.post(
    "",
    response_model=RecurringExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a recurring schedule",
    description=(
        "Attach a recurring schedule to an existing expense. "
        "Only one schedule per expense is allowed. "
        "Frequencies: DAILY, WEEKLY, MONTHLY, YEARLY."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Expense not found"},
        409: {"model": ErrorResponse, "description": "Duplicate schedule (DUPLICATE_RECURRING)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_recurring(
    data: RecurringExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringExpenseResponse:
    """Create a new recurring schedule for an expense."""
    rec = await recurring_service.create(db, data)
    return RecurringExpenseResponse.model_validate(rec)


@router.get(
    "",
    response_model=list[RecurringExpenseResponse],
    status_code=status.HTTP_200_OK,
    summary="List all recurring schedules",
    description="Retrieve all recurring expense schedules.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def list_recurring(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RecurringExpenseResponse]:
    """Return all recurring expense schedules."""
    schedules = await recurring_service.list_all(db)
    return [RecurringExpenseResponse.model_validate(r) for r in schedules]


@router.get(
    "/{rec_id}",
    response_model=RecurringExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Get recurring schedule by ID",
    description="Retrieve a specific recurring schedule by UUID.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Schedule not found"},
    },
)
async def get_recurring(
    rec_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringExpenseResponse:
    """Return a recurring schedule by UUID."""
    rec = await recurring_service.get_by_id(db, rec_id)
    return RecurringExpenseResponse.model_validate(rec)


@router.put(
    "/{rec_id}",
    response_model=RecurringExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a recurring schedule",
    description="Update frequency, start_date, or end_date on a recurring schedule.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Schedule not found"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def update_recurring(
    rec_id: uuid.UUID,
    data: RecurringExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringExpenseResponse:
    """Update a recurring schedule's fields."""
    rec = await recurring_service.update(db, rec_id, data)
    return RecurringExpenseResponse.model_validate(rec)


@router.delete(
    "/{rec_id}",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a recurring schedule",
    description="Permanently delete a recurring expense schedule.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Schedule not found"},
    },
)
async def delete_recurring(
    rec_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """Delete a recurring schedule."""
    await recurring_service.delete(db, rec_id)
    return SuccessResponse(message="Recurring schedule deleted.")


@router.patch(
    "/{rec_id}/enable",
    response_model=RecurringExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Enable a recurring schedule",
    description="Re-enable a previously disabled (paused) recurring schedule.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Schedule not found"},
    },
)
async def enable_recurring(
    rec_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringExpenseResponse:
    """Enable a paused recurring schedule."""
    rec = await recurring_service.enable(db, rec_id)
    return RecurringExpenseResponse.model_validate(rec)


@router.patch(
    "/{rec_id}/disable",
    response_model=RecurringExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Disable a recurring schedule",
    description="Pause an active recurring schedule. No occurrences will be generated.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Schedule not found"},
    },
)
async def disable_recurring(
    rec_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RecurringExpenseResponse:
    """Disable (pause) a recurring schedule."""
    rec = await recurring_service.disable(db, rec_id)
    return RecurringExpenseResponse.model_validate(rec)


@router.post(
    "/process",
    response_model=dict,
    status_code=status.HTTP_200_OK,
    summary="Process due recurring expenses (Admin)",
    description=(
        "Manually trigger processing of all due recurring expenses. "
        "Normally called by a scheduler; Admin-only for manual execution. "
        "Returns counts: processed, failed, skipped."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Not admin (FORBIDDEN)"},
    },
)
async def process_recurring(
    as_of: date | None = Query(default=None, description="Reference date (defaults to today)."),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Process all due recurring expenses and return execution summary."""
    return await recurring_service.process_due_recurring_expenses(db, as_of=as_of)
