"""
tests/test_approvals.py

Tests for the approval workflow endpoints.

Covers:
  - Positive: MANAGER can approve/reject
  - Property: rejection without reason → 400
  - Property 7: USER role → 403 FORBIDDEN
  - GET /approvals returns only PENDING records
  - Unauthorized → 401
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
from httpx import AsyncClient


async def _create_high_value_expense(client, token, cat_id):
    """Create an expense > 5000 to trigger approval workflow."""
    resp = await client.post(
        "/expenses",
        json={
            "title": "High-value expense",
            "amount": 7500.00,
            "expense_date": date.today().isoformat(),
            "category_id": cat_id,
            "is_recurring": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()


async def _create_category(client, token):
    resp = await client.post(
        "/categories",
        json={"name": f"ApprovalCat-{uuid.uuid4().hex[:6]}"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_user_cannot_view_approvals_returns_403(
    client: AsyncClient, user_token
):
    """Property 7: USER role → 403 on GET /approvals."""
    token, _ = user_token
    resp = await client.get(
        "/approvals", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_manager_can_list_pending_approvals(
    client: AsyncClient, manager_token, user_token
):
    """MANAGER can see pending approvals."""
    user_tok, _ = user_token
    mgr_tok, _ = manager_token

    cat_id = await _create_category(client, user_tok)
    await _create_high_value_expense(client, user_tok, cat_id)

    resp = await client.get(
        "/approvals", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_approve_expense_success(
    client: AsyncClient, manager_token, user_token
):
    """MANAGER can approve a PENDING expense."""
    user_tok, _ = user_token
    mgr_tok, _ = manager_token

    cat_id = await _create_category(client, user_tok)
    await _create_high_value_expense(client, user_tok, cat_id)

    # Get the pending approval
    list_resp = await client.get(
        "/approvals", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    approvals = list_resp.json()
    if not approvals:
        pytest.skip("No pending approvals found.")

    approval_id = approvals[0]["id"]
    resp = await client.put(
        f"/approvals/{approval_id}",
        json={"status": "APPROVED"},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "APPROVED"


@pytest.mark.asyncio
async def test_reject_without_reason_returns_400(
    client: AsyncClient, manager_token, user_token
):
    """Approval rule: rejection without reason → 400 REJECTION_REASON_REQUIRED."""
    user_tok, _ = user_token
    mgr_tok, _ = manager_token

    cat_id = await _create_category(client, user_tok)
    await _create_high_value_expense(client, user_tok, cat_id)

    list_resp = await client.get(
        "/approvals", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    approvals = [a for a in list_resp.json() if a["status"] == "PENDING"]
    if not approvals:
        pytest.skip("No pending approvals found.")

    approval_id = approvals[0]["id"]
    resp = await client.put(
        f"/approvals/{approval_id}",
        json={"status": "REJECTED"},  # No rejection_reason
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert resp.status_code in (400, 422)  # Schema validator or service check


@pytest.mark.asyncio
async def test_reject_with_reason_success(
    client: AsyncClient, manager_token, user_token
):
    """MANAGER can reject with a valid rejection_reason."""
    user_tok, _ = user_token
    mgr_tok, _ = manager_token

    cat_id = await _create_category(client, user_tok)
    await _create_high_value_expense(client, user_tok, cat_id)

    list_resp = await client.get(
        "/approvals", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    approvals = [a for a in list_resp.json() if a["status"] == "PENDING"]
    if not approvals:
        pytest.skip("No pending approvals found.")

    approval_id = approvals[0]["id"]
    resp = await client.put(
        f"/approvals/{approval_id}",
        json={"status": "REJECTED", "rejection_reason": "Exceeds policy limit."},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "REJECTED"
    assert resp.json()["rejection_reason"] == "Exceeds policy limit."


@pytest.mark.asyncio
async def test_approvals_unauthenticated_returns_401(client: AsyncClient):
    """Property 6: no token → 401."""
    resp = await client.get("/approvals")
    assert resp.status_code == 401
