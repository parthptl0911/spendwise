"""
app/api/admin/router.py

Admin management API router for SpendWise.

Endpoints:
  POST /admin/invitations            — Admin creates an invitation
  GET  /admin/invitations            — Admin lists their own invitations

All endpoints require ADMIN role.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.admin.schemas import CreateInvitationRequest, InvitationResponse
from app.api.budgets.schemas import AdminBudgetCreate, BudgetCreate, BudgetResponse
from app.database.session import get_db
from app.dependencies.auth import require_admin
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.services.budget_service import budget_service
from app.services.invitation_service import invitation_service

router = APIRouter()


@router.post(
    "/budgets",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or update a budget for a specific user",
)
async def create_budget_for_user(
    data: AdminBudgetCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> BudgetResponse:
    """Allow admins to set or update a monthly budget for any user."""
    budget = await budget_service.create_budget_for_user(
        db,
        target_user_id=data.user_id,
        data=BudgetCreate(
            category_id=data.category_id,
            monthly_limit=data.monthly_limit,
            month=data.month,
            year=data.year,
        ),
        is_combined=data.is_combined,
    )
    return BudgetResponse.model_validate(budget)


@router.post(
    "/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user invitation",
    description=(
        "Admin creates an invitation for a new user. "
        "The system generates a secure token with a 72-hour expiry. "
        "Share the returned invitation_link with the invitee. "
        "Requires ADMIN role."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Not admin (FORBIDDEN)"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_invitation(
    data: CreateInvitationRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> InvitationResponse:
    """Create a new invitation and return the invitation link."""
    return await invitation_service.create_invitation(db, current_user, data)


@router.get(
    "/invitations",
    response_model=list[InvitationResponse],
    status_code=status.HTTP_200_OK,
    summary="List invitations created by this admin",
    description="Retrieve all invitations created by the authenticated admin. Requires ADMIN role.",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Not admin (FORBIDDEN)"},
    },
)
async def list_invitations(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> list[InvitationResponse]:
    """List all invitations created by the current admin."""
    from app.repositories.invitation_repository import invitation_repository
    from app.services.invitation_service import INVITATION_EXPIRY_HOURS

    invitations = await invitation_repository.list_by_creator(db, current_user.id)
    base_url = "http://localhost:8000"
    return [
        InvitationResponse(
            id=inv.id,
            invitation_link=f"{base_url}/auth/invitation/{inv.token}",
            expires_at=inv.expires_at,
            email=inv.email,
            temporary_username=inv.temporary_username,
            role=inv.role,
            is_used=inv.is_used,
        )
        for inv in invitations
    ]
