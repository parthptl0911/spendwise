"""
tests/conftest.py

Shared pytest fixtures for the SpendWise test suite.

Updated to support invitation-only registration:
- Users are created directly via the service layer (bypassing /auth/register)
- This is correct for tests — they should test the API logic, not bypass real DB
- The invitation flow is tested separately in test_invitations.py
"""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import hash_password
from app.database.session import get_db
from app.models.base import Base
from app.models.user import User, UserRole
from main import app

# ---------------------------------------------------------------------------
# Test database — SQLite in-memory via aiosqlite
# ---------------------------------------------------------------------------
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create the async SQLite engine and all tables for the test session."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provide an isolated AsyncSession that rolls back after each test."""
    TestSessionLocal = async_sessionmaker(
        bind=test_engine, expire_on_commit=False, autoflush=False
    )
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provide an async test client with the test DB injected."""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# User creation helpers — use DB directly (bypasses disabled /auth/register)
# ---------------------------------------------------------------------------

async def _create_user_and_login(
    client: AsyncClient,
    db_session: AsyncSession,
    username: str,
    role: UserRole = UserRole.USER,
) -> tuple[str, str]:
    """Create a user directly in the DB and log in to get a token.

    Returns:
        Tuple of (access_token, user_id_str)
    """
    email = f"{username}@test.com"
    password = "TestPass123"

    # Create user directly in the DB (bypasses disabled public registration)
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)

    # Login via the API to get a real JWT token
    login_resp = await client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    return login_resp.json()["access_token"], str(user.id)


@pytest_asyncio.fixture
async def user_token(client: AsyncClient, db_session: AsyncSession):
    """Create a USER-role user and return (token, user_id)."""
    return await _create_user_and_login(client, db_session, "test_user", UserRole.USER)


@pytest_asyncio.fixture
async def manager_token(client: AsyncClient, db_session: AsyncSession):
    """Create a MANAGER-role user and return (token, user_id)."""
    return await _create_user_and_login(
        client, db_session, "test_manager", UserRole.MANAGER
    )


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient, db_session: AsyncSession):
    """Create an ADMIN-role user and return (token, user_id)."""
    return await _create_user_and_login(
        client, db_session, "test_admin", UserRole.ADMIN
    )
