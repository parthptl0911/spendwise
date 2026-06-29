"""
app/api/budgets/router.py

Budgets API router for SpendWise.

Endpoints:
  POST  /budgets       — Create a monthly budget
  GET   /budgets       — List budgets for current user
  GET   /budgets/{id}  — Get a specific budget
  PUT   /budgets/{id}  — Update a budget's monthly limit

All endpoints require authentication. No business logic here.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.budgets.schemas import (
    AdminBudgetCreate,
    BudgetCreate,
    BudgetIncreaseRequestCreate,
    BudgetIncreaseRequestResponse,
    BudgetIncreaseReview,
    BudgetResponse,
    BudgetUpdate,
)
from app.database.session import get_db
from app.dependencies.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.services.budget_service import budget_service

router = APIRouter()


@router.post(
    "",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a budget",
    description=(
        "Create a monthly spending limit for a category. "
        "One budget is allowed per user/category/month/year combination."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_budget(
    data: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    """Create a new monthly budget."""
    budget = await budget_service.create_budget(db, current_user, data)
    return BudgetResponse.model_validate(budget)


@router.post(
    "/requests",
    response_model=BudgetIncreaseRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Request a budget increase",
)
async def create_budget_increase_request(
    data: BudgetIncreaseRequestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetIncreaseRequestResponse:
    """Submit a pending request for a higher monthly budget."""
    request = await budget_service.create_budget_request(db, current_user, data)
    return BudgetIncreaseRequestResponse.model_validate(request)


@router.post(
    "/requests/{request_id}/review",
    response_model=BudgetIncreaseRequestResponse,
    status_code=status.HTTP_200_OK,
    summary="Review a budget increase request",
)
async def review_budget_increase_request(
    request_id: uuid.UUID,
    data: BudgetIncreaseReview,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> BudgetIncreaseRequestResponse:
    """Approve or reject a pending budget increase request."""
    request = await budget_service.review_budget_request(db, current_user, request_id, data)
    return BudgetIncreaseRequestResponse.model_validate(request)


@router.get(
    "",
    response_model=list[BudgetResponse],
    status_code=status.HTTP_200_OK,
    summary="List budgets",
    description="Retrieve all budgets for the authenticated user.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
async def list_budgets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[BudgetResponse]:
    """Return all budgets for the current user."""
    budgets = await budget_service.get_budgets(db, current_user)
    return [BudgetResponse.model_validate(b) for b in budgets]


@router.get(
    "/{budget_id}",
    response_model=BudgetResponse,
    status_code=status.HTTP_200_OK,
    summary="Get budget by ID",
    description="Retrieve a specific budget by UUID (owner only).",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Budget not found (NOT_FOUND)"},
    },
)
async def get_budget(
    budget_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    """Return a single budget by UUID."""
    budget = await budget_service.get_budget(db, current_user, budget_id)
    return BudgetResponse.model_validate(budget)


@router.put(
    "/{budget_id}",
    response_model=BudgetResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a budget",
    description=(
        "Update the monthly_limit of a budget. "
        "remaining_amount is automatically recalculated."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Budget not found (NOT_FOUND)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def update_budget(
    budget_id: uuid.UUID,
    data: BudgetUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    """Update a budget's monthly limit."""
    budget = await budget_service.update_budget(db, current_user, budget_id, data)
    return BudgetResponse.model_validate(budget)
