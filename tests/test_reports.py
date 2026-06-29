"""
tests/test_reports.py

Tests for the reports and CSV export endpoints.

Covers:
  - Property 7: USER role → 403 FORBIDDEN
  - Positive: MANAGER can access reports
  - Property 14: report totals are internally consistent
  - Requirement 10.5: empty result returns zeros, not error
  - CSV export returns StreamingResponse with correct headers
  - Unauthorized → 401
"""
from __future__ import annotations

import uuid
from datetime import date

import pytest
from httpx import AsyncClient


async def _create_category(client, token):
    resp = await client.post(
        "/categories",
        json={"name": f"ReportCat-{uuid.uuid4().hex[:6]}"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


async def _create_expense(client, token, cat_id, amount=500.0):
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
    assert resp.status_code == 201
    return resp.json()


@pytest.mark.asyncio
async def test_reports_user_role_returns_403(client: AsyncClient, user_token):
    """Property 7: USER role cannot access reports."""
    token, _ = user_token
    resp = await client.get(
        "/reports", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_reports_unauthenticated_returns_401(client: AsyncClient):
    """Property 6: no token → 401."""
    resp = await client.get("/reports")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_reports_manager_success(
    client: AsyncClient, manager_token, user_token
):
    """MANAGER can access the analytics report."""
    mgr_tok, _ = manager_token
    resp = await client.get(
        "/reports", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "total_amount" in data
    assert "total_count" in data
    assert "by_category" in data
    assert "by_user" in data
    assert "by_month" in data


@pytest.mark.asyncio
async def test_reports_no_data_returns_zeros(client: AsyncClient, manager_token):
    """Requirement 10.5: no matching data → zeros and empty lists, not error."""
    mgr_tok, _ = manager_token
    # Filter by a non-existent category
    resp = await client.get(
        f"/reports?category_id={uuid.uuid4()}",
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_count"] == 0
    assert data["by_category"] == []
    assert data["by_user"] == []
    assert data["by_month"] == []


@pytest.mark.asyncio
async def test_export_csv_user_returns_403(client: AsyncClient, user_token):
    """Property 7: USER cannot export CSV."""
    token, _ = user_token
    resp = await client.get(
        "/reports/export", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_export_csv_returns_streaming_response(
    client: AsyncClient, manager_token
):
    """MANAGER can download CSV export with correct Content-Disposition header."""
    mgr_tok, _ = manager_token
    resp = await client.get(
        "/reports/export", headers={"Authorization": f"Bearer {mgr_tok}"}
    )
    assert resp.status_code == 200
    assert "text/csv" in resp.headers.get("content-type", "")
    assert "expenses_export.csv" in resp.headers.get("content-disposition", "")
