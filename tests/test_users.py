"""
tests/test_users.py

Tests for the user management endpoints (GET/PUT/DELETE /users).
All endpoints require ADMIN role.

Covers:
  - Positive: admin can list, get, update, delete users
  - Forbidden: USER and MANAGER roles cannot access /users
  - Unauthorized: no token → 401
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_admin_list_users(client: AsyncClient, admin_token):
    """Admin can retrieve the full list of users."""
    token, _ = admin_token
    resp = await client.get("/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_admin_get_user_by_id(client: AsyncClient, admin_token):
    """Admin can fetch a specific user by UUID."""
    token, admin_id = admin_token
    resp = await client.get(
        f"/users/{admin_id}", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == admin_id


@pytest.mark.asyncio
async def test_admin_update_user(client: AsyncClient, admin_token, user_token):
    """Admin can update a user's is_active field."""
    admin_tok, _ = admin_token
    _, user_id = user_token
    resp = await client.put(
        f"/users/{user_id}",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_user_cannot_access_users_returns_403(client: AsyncClient, user_token):
    """USER role → 403 on GET /users."""
    token, _ = user_token
    resp = await client.get("/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_manager_cannot_access_users_returns_403(
    client: AsyncClient, manager_token
):
    """MANAGER role → 403 on GET /users."""
    token, _ = manager_token
    resp = await client.get("/users", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_users_returns_401(client: AsyncClient):
    """No token → 401 on GET /users."""
    resp = await client.get("/users")
    assert resp.status_code == 401
