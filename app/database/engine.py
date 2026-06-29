"""
app/database/engine.py

SQLAlchemy async engine and session factory for SpendWise.

Creates a single shared async engine and sessionmaker that are used throughout
the application. The engine connects to PostgreSQL via asyncpg.

Never import this module directly in business logic — always use the
get_db dependency from app/database/session.py instead.
"""
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

# ---------------------------------------------------------------------------
# Async engine
# ---------------------------------------------------------------------------
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,       # Log SQL statements only in DEBUG mode
    pool_pre_ping=True,        # Verify connections before use (handles stale TCP)
    pool_size=10,              # Base connection pool size
    max_overflow=20,           # Extra connections allowed beyond pool_size
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,    # Don't expire objects after commit (needed for async)
    autoflush=False,
    autocommit=False,
)
