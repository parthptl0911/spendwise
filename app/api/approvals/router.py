"""
app/api/approvals/router.py

Approvals API router for SpendWise.

Endpoints:
  GET  /approvals       — List all pending approvals (MANAGER/ADMIN only)
  PUT  /approvals/{id}  — Approve or reject an expense (MANAGER/ADMIN only)

No business logic here. Delegates to approval_service.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.approvals.schemas import ApprovalActionRequest, ApprovalResponse
from app.database.session import get_db
from app.dependencies.auth import require_manager
from app.models.user import User
from app.schemas.common import ErrorResponse
from app.services.approval_service import approval_service

router = APIRouter()


@router.get(
    "",
    response_model=list[ApprovalResponse],
    status_code=status.HTTP_200_OK,
    summary="List pending approvals",
    description=(
        "Retrieve all expenses awaiting manager or admin approval. "
        "Requires MANAGER or ADMIN role."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
    },
)
async def list_pending_approvals(
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
) -> list[ApprovalResponse]:
    """Return all PENDING approval records."""
    approvals = await approval_service.get_pending_approvals(db)
    return [ApprovalResponse.model_validate(a) for a in approvals]


@router.put(
    "/{approval_id}",
    response_model=ApprovalResponse,
    status_code=status.HTTP_200_OK,
    summary="Approve or reject an expense",
    description=(
        "Approve or reject a pending expense. "
        "Rejection requires a non-empty rejection_reason. "
        "Requires MANAGER or ADMIN role."
    ),
    responses={
        400: {"model": ErrorResponse, "description": "Missing rejection reason (REJECTION_REASON_REQUIRED)"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Insufficient role (FORBIDDEN)"},
        404: {"model": ErrorResponse, "description": "Approval not found (NOT_FOUND)"},
    },
)
async def process_approval(
    approval_id: uuid.UUID,
    action: ApprovalActionRequest,
    current_user: User = Depends(require_manager),
    db: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    """Process an approve or reject action on a pending approval."""
    approval = await approval_service.process_action(
        db, current_user, approval_id, action
    )
    return ApprovalResponse.model_validate(approval)
