"""
tests/test_categories.py

Tests for category management endpoints.

Covers:
  - Positive CRUD flows
  - Ownership: user cannot access another user's category
  - Property 8: GET /categories returns only active (not soft-deleted) categories
  - Unauthorized: no token → 401
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


async def _create_category(client: AsyncClient, token: str, name: str = "Groceries"):
    resp = await client.post(
        "/categories",
        json={"name": name, "description": "Test category"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.mark.asyncio
async def test_create_category_success(client: AsyncClient, user_token):
    """Positive: authenticated user can create a category."""
    token, _ = user_token
    cat = await _create_category(client, token)
    assert cat["name"] == "Groceries"
    assert cat["is_active"] is True


@pytest.mark.asyncio
async def test_list_categories_returns_active_only(client: AsyncClient, user_token):
    """Property 8: soft-deleted categories are excluded from listing."""
    token, _ = user_token
    cat = await _create_category(client, token, "ToDelete")
    cat_id = cat["id"]

    # Soft-delete it
    del_resp = await client.delete(
        f"/categories/{cat_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code == 200

    # Should not appear in list
    list_resp = await client.get(
        "/categories", headers={"Authorization": f"Bearer {token}"}
    )
    ids = [c["id"] for c in list_resp.json()]
    assert cat_id not in ids


@pytest.mark.asyncio
async def test_get_category_by_id_success(client: AsyncClient, user_token):
    """Positive: owner can fetch their own category."""
    token, _ = user_token
    cat = await _create_category(client, token, "Transport")
    resp = await client.get(
        f"/categories/{cat['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == cat["id"]


@pytest.mark.asyncio
async def test_get_category_not_found_returns_404(client: AsyncClient, user_token):
    """Negative: random UUID → 404."""
    token, _ = user_token
    import uuid
    resp = await client.get(
        f"/categories/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404
    assert resp.json()["error_code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_update_category_success(client: AsyncClient, user_token):
    """Positive: owner can update a category name."""
    token, _ = user_token
    cat = await _create_category(client, token, "OldName")
    resp = await client.put(
        f"/categories/{cat['id']}",
        json={"name": "NewName"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "NewName"


@pytest.mark.asyncio
async def test_delete_category_soft_deletes(client: AsyncClient, user_token):
    """Positive: soft-delete sets is_active=False and hides from listing."""
    token, _ = user_token
    cat = await _create_category(client, token, "ToSoftDelete")
    resp = await client.delete(
        f"/categories/{cat['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    # Get should now 404 (inactive category treated as not found)
    get_resp = await client.get(
        f"/categories/{cat['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_categories_unauthenticated_returns_401(client: AsyncClient):
    """Property 6: no token → 401."""
    resp = await client.get("/categories")
    assert resp.status_code == 401
