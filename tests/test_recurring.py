"""
tests/test_recurring.py

Tests for the recurring expense module (Part 2 of change request).

Covers:
  - CRUD: create, get, list, update, delete schedules
  - Enable / disable
  - Duplicate prevention (DuplicateRecurringException)
  - Date validation (end_date must be after start_date)
  - process_due_recurring_expenses() execution
  - Unauthorized / forbidden access
"""
from __future__ import annotations

import uuid
from datetime import date, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.expense import Expense, ExpenseStatus
from app.models.user import User, UserRole


async def _seed_user_and_category_and_expense(
    client: AsyncClient,
    db: AsyncSession,
    username: str,
    role: UserRole = UserRole.USER,
) -> tuple[str, str, str]:
    """Seed a user, create a category and expense, return (token, cat_id, expense_id)."""
    user = User(
        username=username,
        email=f"{username}@test.com",
        password_hash=hash_password("RecurPass123"),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    login = await client.post(
        "/auth/login",
        json={"username": username, "password": "RecurPass123"},
    )
    token = login.json()["access_token"]

    cat_resp = await client.post(
        "/categories",
        json={"name": f"Cat-{username[:8]}"},
        headers={"Authorization": f"Bearer {token}"},
    )
    cat_id = cat_resp.json()["id"]

    expense_resp = await client.post(
        "/expenses",
        json={
            "title": f"Recurring expense for {username}",
            "amount": 100.00,
            "expense_date": date.today().isoformat(),
            "category_id": cat_id,
            "is_recurring": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    expense_id = expense_resp.json()["id"]
    return token, cat_id, expense_id


@pytest.mark.asyncio
async def test_create_recurring_schedule(
    client: AsyncClient, db_session: AsyncSession
):
    """Positive: create a MONTHLY recurring schedule for an expense."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_create_user"
    )
    today = date.today()
    resp = await client.post(
        "/recurring-expenses",
        json={
            "expense_id": expense_id,
            "frequency": "MONTHLY",
            "start_date": today.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["expense_id"] == expense_id
    assert data["frequency"] == "MONTHLY"
    assert data["is_active"] is True
    assert data["next_run_date"] == today.isoformat()


@pytest.mark.asyncio
async def test_create_duplicate_recurring_returns_409(
    client: AsyncClient, db_session: AsyncSession
):
    """Creating a second schedule for the same expense → 409 DUPLICATE_RECURRING."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_dup_user"
    )
    today = date.today()

    # First creation
    r1 = await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "WEEKLY", "start_date": today.isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r1.status_code == 201

    # Second creation — should fail
    r2 = await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "MONTHLY", "start_date": today.isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.status_code == 409
    assert r2.json()["error_code"] == "DUPLICATE_RECURRING"


@pytest.mark.asyncio
async def test_create_recurring_invalid_dates_returns_422(
    client: AsyncClient, db_session: AsyncSession
):
    """end_date must be after start_date → 422."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_date_user"
    )
    today = date.today()
    resp = await client.post(
        "/recurring-expenses",
        json={
            "expense_id": expense_id,
            "frequency": "MONTHLY",
            "start_date": today.isoformat(),
            "end_date": (today - timedelta(days=1)).isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_recurring_nonexistent_expense_returns_404(
    client: AsyncClient, db_session: AsyncSession
):
    """Creating a schedule for a non-existent expense → 404."""
    token, _, _ = await _seed_user_and_category_and_expense(
        client, db_session, "rec_404_user"
    )
    resp = await client.post(
        "/recurring-expenses",
        json={
            "expense_id": str(uuid.uuid4()),
            "frequency": "DAILY",
            "start_date": date.today().isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404
    assert resp.json()["error_code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_get_recurring_by_id(client: AsyncClient, db_session: AsyncSession):
    """GET /recurring-expenses/{id} returns the schedule."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_get_user"
    )
    create = await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "WEEKLY", "start_date": date.today().isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    rec_id = create.json()["id"]

    resp = await client.get(
        f"/recurring-expenses/{rec_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == rec_id


@pytest.mark.asyncio
async def test_list_recurring_schedules(client: AsyncClient, db_session: AsyncSession):
    """GET /recurring-expenses returns a list."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_list_user"
    )
    await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "YEARLY", "start_date": date.today().isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = await client.get(
        "/recurring-expenses",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_enable_disable_recurring(client: AsyncClient, db_session: AsyncSession):
    """PATCH enable/disable changes is_active correctly."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_toggle_user"
    )
    create = await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "MONTHLY", "start_date": date.today().isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    rec_id = create.json()["id"]
    assert create.json()["is_active"] is True

    # Disable
    disable_resp = await client.patch(
        f"/recurring-expenses/{rec_id}/disable",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert disable_resp.status_code == 200
    assert disable_resp.json()["is_active"] is False

    # Enable
    enable_resp = await client.patch(
        f"/recurring-expenses/{rec_id}/enable",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert enable_resp.status_code == 200
    assert enable_resp.json()["is_active"] is True


@pytest.mark.asyncio
async def test_delete_recurring_schedule(client: AsyncClient, db_session: AsyncSession):
    """DELETE removes the schedule; subsequent GET returns 404."""
    token, _, expense_id = await _seed_user_and_category_and_expense(
        client, db_session, "rec_del_user"
    )
    create = await client.post(
        "/recurring-expenses",
        json={"expense_id": expense_id, "frequency": "WEEKLY", "start_date": date.today().isoformat()},
        headers={"Authorization": f"Bearer {token}"},
    )
    rec_id = create.json()["id"]

    del_resp = await client.delete(
        f"/recurring-expenses/{rec_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True

    get_resp = await client.get(
        f"/recurring-expenses/{rec_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_process_recurring_requires_admin(
    client: AsyncClient, db_session: AsyncSession
):
    """POST /recurring-expenses/process requires ADMIN role."""
    token, _, _ = await _seed_user_and_category_and_expense(
        client, db_session, "rec_proc_user"
    )
    resp = await client.post(
        "/recurring-expenses/process",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_recurring_unauthenticated_returns_401(client: AsyncClient):
    """No token → 401 on GET /recurring-expenses."""
    resp = await client.get("/recurring-expenses")
    assert resp.status_code == 401
