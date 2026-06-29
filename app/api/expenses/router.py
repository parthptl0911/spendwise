"""
app/api/expenses/router.py

Expenses API router for SpendWise.

Endpoints:
  POST   /expenses       — Create an expense
  GET    /expenses       — List expenses (filtered, paginated)
  GET    /expenses/{id}  — Get a specific expense
  PUT    /expenses/{id}  — Update an expense
  DELETE /expenses/{id}  — Delete an expense

All endpoints require authentication. No business logic here.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.expenses.schemas import (
    ExpenseCreate,
    ExpenseFilters,
    ExpenseResponse,
    ExpenseUpdate,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.expense import ExpenseStatus
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, SuccessResponse
from app.services.expense_service import expense_service

router = APIRouter()


@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an expense",
    description=(
        "Create a new expense. Budget validation runs automatically. "
        "If amount > 5000, status is set to PENDING_APPROVAL and an approval "
        "record is created. Otherwise, status is COMPLETED."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Budget exceeded (BUDGET_EXCEEDED)"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_expense(
    data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    """Create a new expense with budget and approval validation."""
    expense = await expense_service.create_expense(db, current_user, data)
    return ExpenseResponse.model_validate(expense)


@router.get(
    "",
    response_model=PaginatedResponse,
    status_code=status.HTTP_200_OK,
    summary="List expenses",
    description=(
        "Retrieve a paginated list of expenses. Users see only their own expenses. "
        "Managers and Admins see all users' expenses. "
        "Supports filtering by category, date range, status, and tag."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def list_expenses(
    category_id: uuid.UUID | None = Query(default=None),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    status_filter: ExpenseStatus | None = Query(default=None, alias="status"),
    tag: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="expense_date"),
    sort_order: str = Query(default="desc"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse:
    """Return paginated expenses with optional filters."""
    from datetime import date

    filters = ExpenseFilters(
        category_id=category_id,
        start_date=date.fromisoformat(start_date) if start_date else None,
        end_date=date.fromisoformat(end_date) if end_date else None,
        status=status_filter,
        tag=tag,
        page=page,
        page_size=page_size,
        sort_by=sort_by if sort_by in ("expense_date", "amount") else "expense_date",
        sort_order=sort_order if sort_order in ("asc", "desc") else "desc",
    )
    result = await expense_service.get_expenses(db, current_user, filters)
    return PaginatedResponse(
        items=[ExpenseResponse.model_validate(e) for e in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get(
    "/{expense_id}",
    response_model=ExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Get expense by ID",
    description=(
        "Retrieve a specific expense by UUID. "
        "Users can only access their own expenses. "
        "Managers and Admins can access any expense."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Expense not found (NOT_FOUND)"},
    },
)
async def get_expense(
    expense_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    """Return a single expense by UUID."""
    expense = await expense_service.get_expense(db, current_user, expense_id)
    return ExpenseResponse.model_validate(expense)


@router.put(
    "/{expense_id}",
    response_model=ExpenseResponse,
    status_code=status.HTTP_200_OK,
    summary="Update an expense",
    description=(
        "Update one or more fields on an expense. "
        "If amount changes, budget and approval rules are re-evaluated. "
        "Only the expense owner can update."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Budget exceeded (BUDGET_EXCEEDED)"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Expense not found (NOT_FOUND)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def update_expense(
    expense_id: uuid.UUID,
    data: ExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExpenseResponse:
    """Update an expense's fields."""
    expense = await expense_service.update_expense(db, current_user, expense_id, data)
    return ExpenseResponse.model_validate(expense)


@router.delete(
    "/{expense_id}",
    response_model=SuccessResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete an expense",
    description=(
        "Permanently delete an expense. "
        "Only the expense owner or an Admin can delete."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Not the owner (FORBIDDEN)"},
        404: {"model": ErrorResponse, "description": "Expense not found (NOT_FOUND)"},
    },
)
async def delete_expense(
    expense_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SuccessResponse:
    """Permanently delete an expense."""
    await expense_service.delete_expense(db, current_user, expense_id)
    return SuccessResponse(message="Expense deleted successfully.")
