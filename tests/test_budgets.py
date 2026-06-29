"""
tests/test_budgets.py

Tests for budget management and enforcement.

Covers:
  - Positive: create, list, get, update budgets
  - Property 11: remaining_amount = monthly_limit − spent_amount invariant
  - Property 12: budget exceeded blocks expense persistence
  - Requirement 8.7: no budget → expense passes without restriction
  - Unauthorized → 401
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
from httpx import AsyncClient

from app.core.security import hash_password
from app.models.category import Category
from app.models.user import User, UserRole


async def _create_category(client, token):
    resp = await client.post(
        "/categories",
        json={"name": f"BudgetCat-{uuid.uuid4().hex[:6]}"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


async def _create_budget(client, token, cat_id, limit=5000.00):
    today = date.today()
    resp = await client.post(
        "/budgets",
        json={
            "category_id": cat_id,
            "monthly_limit": limit,
            "month": today.month,
            "year": today.year,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()


async def _create_expense(client, token, cat_id, amount):
    resp = await client.post(
        "/expenses",
        json={
            "title": f"Expense-{amount}",
            "amount": amount,
            "expense_date": date.today().isoformat(),
            "category_id": cat_id,
            "is_recurring": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    return resp


@pytest.mark.asyncio
async def test_create_budget_success(client: AsyncClient, user_token):
    """Positive: budget created with remaining_amount = monthly_limit."""
    token, _ = user_token
    cat_id = await _create_category(client, token)
    budget = await _create_budget(client, token, cat_id, limit=3000.00)
    assert budget["monthly_limit"] == "3000.00"
    assert budget["remaining_amount"] == "3000.00"  # Property 11
    assert budget["spent_amount"] == "0.00"


@pytest.mark.asyncio
async def test_budget_exceeded_returns_400(client: AsyncClient, user_token):
    """Property 12: expense exceeding budget → 400 BUDGET_EXCEEDED."""
    token, _ = user_token
    cat_id = await _create_category(client, token)
    await _create_budget(client, token, cat_id, limit=1000.00)

    # Try to create expense larger than budget limit
    resp = await _create_expense(client, token, cat_id, amount=1500.00)
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "BUDGET_EXCEEDED"


@pytest.mark.asyncio
async def test_budget_does_not_block_when_no_budget_exists(
    client: AsyncClient, user_token
):
    """Requirement 8.7: no budget → expense is not restricted."""
    token, _ = user_token
    cat_id = await _create_category(client, token)
    # No budget created for this category
    resp = await _create_expense(client, token, cat_id, amount=9999.00)
    # Amount > 5000 so it becomes PENDING_APPROVAL but is NOT blocked
    assert resp.status_code == 201
    assert resp.json()["status"] in ("COMPLETED", "PENDING_APPROVAL")


@pytest.mark.asyncio
async def test_update_budget_recalculates_remaining(client: AsyncClient, user_token):
    """Property 11: after updating limit, remaining_amount = new_limit − spent."""
    token, _ = user_token
    cat_id = await _create_category(client, token)
    budget = await _create_budget(client, token, cat_id, limit=2000.00)
    budget_id = budget["id"]

    resp = await client.put(
        f"/budgets/{budget_id}",
        json={"monthly_limit": 4000.00},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["monthly_limit"] == "4000.00"
    # remaining = 4000 - 0 (no expenses yet) = 4000
    assert data["remaining_amount"] == "4000.00"


@pytest.mark.asyncio
async def test_admin_can_create_budget_for_any_user(
    client: AsyncClient, admin_token, db_session
):
    """Admin should be able to set a budget for another user."""
    admin_access_token, _ = admin_token

    target_user = User(
        username="target_user",
        email="target_user@example.com",
        password_hash=hash_password("TestPass123"),
        role=UserRole.USER,
        is_active=True,
    )
    db_session.add(target_user)
    await db_session.flush()
    await db_session.refresh(target_user)

    category = Category(
        user_id=target_user.id,
        name="Admin Budget Category",
        description="Test category",
        is_active=True,
    )
    db_session.add(category)
    await db_session.flush()
    await db_session.refresh(category)

    resp = await client.post(
        "/admin/budgets",
        json={
            "user_id": str(target_user.id),
            "category_id": str(category.id),
            "monthly_limit": 2500.00,
            "month": date.today().month,
            "year": date.today().year,
            "is_combined": False,
        },
        headers={"Authorization": f"Bearer {admin_access_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user_id"] == str(target_user.id)
    assert data["monthly_limit"] == "2500.00"


@pytest.mark.asyncio
async def test_user_can_request_budget_increase(client: AsyncClient, user_token):
    """A user should be able to request an increase for an existing budget."""
    token, _ = user_token
    cat_id = await _create_category(client, token)
    budget = await _create_budget(client, token, cat_id, limit=1000.00)

    resp = await client.post(
        "/budgets/requests",
        json={
            "budget_id": budget["id"],
            "requested_amount": 2000.00,
            "reason": "Business travel",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "PENDING"
    assert data["requested_amount"] == "2000.00"


@pytest.mark.asyncio
async def test_budgets_unauthenticated_returns_401(client: AsyncClient):
    """Property 6: no token → 401."""
    resp = await client.get("/budgets")
    assert resp.status_code == 401
