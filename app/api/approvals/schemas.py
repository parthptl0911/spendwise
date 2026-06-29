"""
app/api/approvals/schemas.py

Pydantic V2 schemas for the SpendWise approvals endpoints.

Schemas:
  ApprovalResponse      — Response for approval endpoints
  ApprovalActionRequest — Body for PUT /approvals/{id}
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.approval import ApprovalStatus


class ApprovalResponse(BaseModel):
    """Full approval record returned by approval endpoints.

    Attributes:
        id:               Approval UUID.
        expense_id:       UUID of the expense awaiting approval.
        approver_id:      UUID of the manager/admin who acted; None if pending.
        status:           Current ApprovalStatus.
        rejection_reason: Reason for rejection (if REJECTED).
        approved_at:      Timestamp of the approval action (if acted upon).
        created_at:       When the approval record was created.
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                "expense_id": "7de55f64-1234-4562-b3fc-2c963f66afa6",
                "approver_id": None,
                "status": "PENDING",
                "rejection_reason": None,
                "approved_at": None,
                "created_at": "2024-01-15T10:30:00Z",
            }
        },
    )

    id: uuid.UUID
    expense_id: uuid.UUID
    approver_id: uuid.UUID | None
    status: ApprovalStatus
    rejection_reason: str | None
    approved_at: datetime | None
    created_at: datetime


class ApprovalActionRequest(BaseModel):
    """Request body for approving or rejecting an expense (PUT /approvals/{id}).

    Business rules enforced:
      - rejection_reason is REQUIRED when status=REJECTED (HTTP 400 otherwise)
      - rejection_reason must be non-empty when provided

    Attributes:
        status:           APPROVED or REJECTED.
        rejection_reason: Required when status=REJECTED; optional for APPROVED.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "APPROVED",
                "rejection_reason": None,
            }
        }
    )

    status: ApprovalStatus = Field(
        ..., description="New approval status (APPROVED or REJECTED)."
    )
    rejection_reason: str | None = Field(
        default=None,
        description="Required when status=REJECTED. Must be non-empty.",
    )

    @model_validator(mode="after")
    def validate_rejection_reason(self) -> "ApprovalActionRequest":
        """Ensure rejection_reason is provided and non-empty when rejecting."""
        if self.status == ApprovalStatus.REJECTED:
            if not self.rejection_reason or not self.rejection_reason.strip():
                raise ValueError(
                    "rejection_reason is required and must be non-empty when rejecting."
                )
        return self
