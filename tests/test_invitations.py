"""
tests/test_invitations.py

Tests for invitation-only registration (Part 1 of change request).

Covers:
  - Admin can create invitations (POST /admin/invitations)
  - Non-admin cannot create invitations (403)
  - Validate invitation token (GET /auth/invitation/{token})
  - Complete registration via valid token (POST /auth/complete-registration)
  - Expired invitation raises 400 INVITATION_EXPIRED
  - Used invitation raises 400 INVITATION_ALREADY_USED
  - Invalid token raises 404 INVITATION_NOT_FOUND
  - Registration with taken username raises conflict
  - Login history is written on both success and failure
  - Profile management: GET/PUT /users/profile
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.invitation import UserInvitation
from app.models.user import User, UserRole


async def _get_admin_token(client: AsyncClient, db: AsyncSession) -> tuple[str, str]:
    """Helper: create an admin user and return (token, user_id)."""
    admin = User(
        username="inv_admin",
        email="inv_admin@test.com",
        password_hash=hash_password("AdminPass123"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db.add(admin)
    await db.flush()
    await db.refresh(admin)
    login = await client.post(
        "/auth/login",
        json={"username": "inv_admin", "password": "AdminPass123"},
    )
    return login.json()["access_token"], str(admin.id)


async def _get_user_token(client: AsyncClient, db: AsyncSession) -> tuple[str, str]:
    """Helper: create a regular user and return (token, user_id)."""
    user = User(
        username="inv_user",
        email="inv_user@test.com",
        password_hash=hash_password("UserPass123"),
        role=UserRole.USER,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    login = await client.post(
        "/auth/login",
        json={"username": "inv_user", "password": "UserPass123"},
    )
    return login.json()["access_token"], str(user.id)


# ---------------------------------------------------------------------------
# Creating invitations
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_admin_can_create_invitation(
    client: AsyncClient, db_session: AsyncSession
):
    """Admin can create an invitation and receive a link with expiry."""
    token, _ = await _get_admin_token(client, db_session)
    resp = await client.post(
        "/admin/invitations",
        json={
            "email": "newmember@test.com",
            "temporary_username": "new_member",
            "role": "USER",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "invitation_link" in data
    assert "expires_at" in data
    assert data["email"] == "newmember@test.com"
    assert data["is_used"] is False


@pytest.mark.asyncio
async def test_non_admin_cannot_create_invitation(
    client: AsyncClient, db_session: AsyncSession
):
    """USER role → 403 on POST /admin/invitations."""
    token, _ = await _get_user_token(client, db_session)
    resp = await client.post(
        "/admin/invitations",
        json={
            "email": "someone@test.com",
            "temporary_username": "someone",
            "role": "USER",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
    assert resp.json()["error_code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_unauthenticated_cannot_create_invitation(client: AsyncClient):
    """No token → 401 on POST /admin/invitations."""
    resp = await client.post(
        "/admin/invitations",
        json={
            "email": "anon@test.com",
            "temporary_username": "anon",
            "role": "USER",
        },
    )
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Validating invitations
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_validate_valid_invitation(
    client: AsyncClient, db_session: AsyncSession
):
    """GET /auth/invitation/{token} with a valid token returns prefill data."""
    admin_tok, admin_id = await _get_admin_token(client, db_session)

    # Create invitation via API
    create_resp = await client.post(
        "/admin/invitations",
        json={
            "email": "valid_invitee@test.com",
            "temporary_username": "valid_invitee",
            "role": "USER",
        },
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    link = create_resp.json()["invitation_link"]
    token = link.split("/")[-1]

    resp = await client.get(f"/auth/invitation/{token}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "valid_invitee@test.com"
    assert data["temporary_username"] == "valid_invitee"


@pytest.mark.asyncio
async def test_validate_nonexistent_invitation_returns_404(client: AsyncClient):
    """GET /auth/invitation/badtoken → 404 INVITATION_NOT_FOUND."""
    resp = await client.get("/auth/invitation/totally_made_up_token_xyz")
    assert resp.status_code == 404
    assert resp.json()["error_code"] == "INVITATION_NOT_FOUND"


@pytest.mark.asyncio
async def test_validate_expired_invitation_returns_400(
    client: AsyncClient, db_session: AsyncSession
):
    """Expired invitation token → 400 INVITATION_EXPIRED."""
    # Seed an expired invitation directly
    import secrets
    from app.models.user import User as UserModel, UserRole as Role

    admin = User(
        username="exp_admin",
        email="exp_admin@test.com",
        password_hash=hash_password("Pass1234"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    await db_session.flush()

    expired_token = secrets.token_urlsafe(32)
    inv = UserInvitation(
        email="expired@test.com",
        temporary_username="expired_user",
        role=UserRole.USER,
        token=expired_token,
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        is_used=False,
        created_by=admin.id,
    )
    db_session.add(inv)
    await db_session.flush()

    resp = await client.get(f"/auth/invitation/{expired_token}")
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "INVITATION_EXPIRED"


# ---------------------------------------------------------------------------
# Complete registration
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_registration_success(
    client: AsyncClient, db_session: AsyncSession
):
    """Full flow: admin creates invitation → user completes registration → login."""
    admin_tok, _ = await _get_admin_token(client, db_session)

    create_resp = await client.post(
        "/admin/invitations",
        json={
            "email": "newjoiner@test.com",
            "temporary_username": "newjoiner",
            "role": "USER",
        },
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert create_resp.status_code == 201
    link = create_resp.json()["invitation_link"]
    token = link.split("/")[-1]

    # Complete registration
    reg_resp = await client.post(
        "/auth/complete-registration",
        json={
            "token": token,
            "username": "newjoiner_final",
            "password": "NewPass123",
        },
    )
    assert reg_resp.status_code == 201
    data = reg_resp.json()
    assert data["username"] == "newjoiner_final"
    assert "password_hash" not in data

    # Can now log in
    login_resp = await client.post(
        "/auth/login",
        json={"username": "newjoiner_final", "password": "NewPass123"},
    )
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()


@pytest.mark.asyncio
async def test_complete_registration_used_token_returns_400(
    client: AsyncClient, db_session: AsyncSession
):
    """Using an already-used invitation token → 400 INVITATION_ALREADY_USED."""
    import secrets

    admin = User(
        username="used_tok_admin",
        email="used_tok_admin@test.com",
        password_hash=hash_password("Pass1234"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin)
    await db_session.flush()

    used_token = secrets.token_urlsafe(32)
    inv = UserInvitation(
        email="used@test.com",
        temporary_username="used_user",
        role=UserRole.USER,
        token=used_token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
        is_used=True,  # already used
        created_by=admin.id,
    )
    db_session.add(inv)
    await db_session.flush()

    resp = await client.post(
        "/auth/complete-registration",
        json={"token": used_token, "username": "used_user", "password": "Pass1234"},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "INVITATION_ALREADY_USED"


@pytest.mark.asyncio
async def test_complete_registration_taken_username_returns_conflict(
    client: AsyncClient, db_session: AsyncSession
):
    """Complete registration with an already-taken username → 400 USER_ALREADY_EXISTS."""
    import secrets

    # Seed existing user with that username
    existing = User(
        username="taken_username",
        email="taken@test.com",
        password_hash=hash_password("Pass1234"),
        role=UserRole.USER,
        is_active=True,
    )
    admin = User(
        username="conflict_admin",
        email="conflict_admin@test.com",
        password_hash=hash_password("Pass1234"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add_all([existing, admin])
    await db_session.flush()

    token_str = secrets.token_urlsafe(32)
    inv = UserInvitation(
        email="conflict_invitee@test.com",
        temporary_username="conflict_invitee",
        role=UserRole.USER,
        token=token_str,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
        is_used=False,
        created_by=admin.id,
    )
    db_session.add(inv)
    await db_session.flush()

    resp = await client.post(
        "/auth/complete-registration",
        json={"token": token_str, "username": "taken_username", "password": "Pass1234"},
    )
    assert resp.status_code == 400
    assert resp.json()["error_code"] == "USER_ALREADY_EXISTS"


# ---------------------------------------------------------------------------
# Profile management
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_profile(client: AsyncClient, user_token):
    """GET /users/profile returns current user's profile."""
    token, user_id = user_token
    resp = await client.get(
        "/users/profile", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == user_id
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_update_profile_username(client: AsyncClient, user_token):
    """PUT /users/profile can update username."""
    token, _ = user_token
    resp = await client.put(
        "/users/profile",
        json={"username": "updated_test_user"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["username"] == "updated_test_user"


@pytest.mark.asyncio
async def test_update_profile_full_name(client: AsyncClient, user_token):
    """PUT /users/profile can update full_name."""
    token, _ = user_token
    resp = await client.put(
        "/users/profile",
        json={"full_name": "Test User Full"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Test User Full"


@pytest.mark.asyncio
async def test_profile_unauthenticated_returns_401(client: AsyncClient):
    """No token → 401 on GET /users/profile."""
    resp = await client.get("/users/profile")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Login history
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_login_history_visible_to_owner(
    client: AsyncClient, db_session: AsyncSession
):
    """User can view their own login history."""
    user = User(
        username="hist_user",
        email="hist_user@test.com",
        password_hash=hash_password("HistPass123"),
        role=UserRole.USER,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()

    login_resp = await client.post(
        "/auth/login",
        json={"username": "hist_user", "password": "HistPass123"},
    )
    token = login_resp.json()["access_token"]

    hist_resp = await client.get(
        "/users/login-history", headers={"Authorization": f"Bearer {token}"}
    )
    assert hist_resp.status_code == 200
    assert isinstance(hist_resp.json(), list)
    # At least the login above should be recorded
    assert len(hist_resp.json()) >= 1


@pytest.mark.asyncio
async def test_login_history_unauthenticated_returns_401(client: AsyncClient):
    """No token → 401 on GET /users/login-history."""
    resp = await client.get("/users/login-history")
    assert resp.status_code == 401
