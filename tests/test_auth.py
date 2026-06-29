"""
tests/test_auth.py

Tests for the authentication module.

Registration tests now reflect the invitation-only system:
  - POST /auth/register returns 403 (disabled)
  - POST /auth/complete-registration + GET /auth/invitation/{token} tested separately
  - Login, refresh, logout, /me tests use users created directly in the test DB
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User, UserRole


async def _seed_user(
    db: AsyncSession,
    username: str,
    password: str = "TestPass123",
    role: UserRole = UserRole.USER,
) -> User:
    """Helper: insert a user directly into the test DB."""
    user = User(
        username=username,
        email=f"{username}@test.com",
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


# ---------------------------------------------------------------------------
# Registration endpoint behaviour (now disabled)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_register_is_disabled(client: AsyncClient):
    """POST /auth/register returns 403 — public registration is disabled."""
    resp = await client.post(
        "/auth/register",
        json={"username": "anyone", "email": "anyone@test.com", "password": "Pass1234"},
    )
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_register_short_password_returns_422(client: AsyncClient):
    """Validation still fires before business logic: short password → 422."""
    resp = await client.post(
        "/auth/register",
        json={"username": "dave", "email": "dave@test.com", "password": "short"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email_returns_422(client: AsyncClient):
    """Validation still fires: malformed email → 422."""
    resp = await client.post(
        "/auth/register",
        json={"username": "eve", "email": "not-an-email", "password": "Pass1234"},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_login_success_returns_tokens(
    client: AsyncClient, db_session: AsyncSession
):
    """Positive: valid credentials return access and refresh tokens."""
    await _seed_user(db_session, "frank_login")
    resp = await client.post(
        "/auth/login",
        json={"username": "frank_login", "password": "TestPass123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_invalid_password_returns_401(
    client: AsyncClient, db_session: AsyncSession
):
    """Negative: wrong password → 401 INVALID_CREDENTIALS."""
    await _seed_user(db_session, "grace_login")
    resp = await client.post(
        "/auth/login",
        json={"username": "grace_login", "password": "WrongPass"},
    )
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_login_unknown_user_returns_401(client: AsyncClient):
    """Negative: non-existent user → 401 INVALID_CREDENTIALS."""
    resp = await client.post(
        "/auth/login",
        json={"username": "nobody_xyz", "password": "Pass1234"},
    )
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "INVALID_CREDENTIALS"


# ---------------------------------------------------------------------------
# Refresh token
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_refresh_valid_token(client: AsyncClient, db_session: AsyncSession):
    """Token refresh round-trip: login → refresh → new access token."""
    await _seed_user(db_session, "hank_refresh")
    login_resp = await client.post(
        "/auth/login",
        json={"username": "hank_refresh", "password": "TestPass123"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    refresh_resp = await client.post(
        "/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_resp.status_code == 200
    assert "access_token" in refresh_resp.json()


@pytest.mark.asyncio
async def test_refresh_invalid_token_returns_401(client: AsyncClient):
    """Negative: bogus refresh token → 401 INVALID_TOKEN."""
    resp = await client.post(
        "/auth/refresh", json={"refresh_token": "not.a.real.token"}
    )
    assert resp.status_code == 401
    assert resp.json()["error_code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_logout_success(client: AsyncClient, db_session: AsyncSession):
    """Positive: logout returns 200 success."""
    await _seed_user(db_session, "irene_logout")
    login_resp = await client.post(
        "/auth/login",
        json={"username": "irene_logout", "password": "TestPass123"},
    )
    token = login_resp.json()["access_token"]

    resp = await client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_me_with_valid_token(client: AsyncClient, db_session: AsyncSession):
    """GET /auth/me returns profile matching seeded user — no password_hash."""
    await _seed_user(db_session, "jake_me")
    login_resp = await client.post(
        "/auth/login",
        json={"username": "jake_me", "password": "TestPass123"},
    )
    token = login_resp.json()["access_token"]

    me_resp = await client.get(
        "/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_resp.status_code == 200
    data = me_resp.json()
    assert data["username"] == "jake_me"
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_get_me_no_token_returns_401(client: AsyncClient):
    """Unauthenticated request → 401."""
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Invitation endpoints
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_validate_invalid_invitation_token_returns_404(client: AsyncClient):
    """GET /auth/invitation/{token} with unknown token → 404."""
    resp = await client.get("/auth/invitation/nonexistent_token_xyz")
    assert resp.status_code == 404
    assert resp.json()["error_code"] == "INVITATION_NOT_FOUND"


@pytest.mark.asyncio
async def test_complete_registration_invalid_token_returns_404(client: AsyncClient):
    """POST /auth/complete-registration with bad token → 404."""
    resp = await client.post(
        "/auth/complete-registration",
        json={
            "token": "bad_token_xyz",
            "username": "newuser",
            "password": "SecurePass123",
        },
    )
    assert resp.status_code == 404
