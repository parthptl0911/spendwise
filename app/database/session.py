"""
app/database/session.py

FastAPI dependency for injecting an async database session.

Usage in a router:
    from fastapi import Depends
    from sqlalchemy.ext.asyncio import AsyncSession
    from app.database.session import get_db

    @router.get("/example")
    async def example_route(db: AsyncSession = Depends(get_db)):
        ...
"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.engine import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async SQLAlchemy session for the duration of a request.

    This is a FastAPI dependency. It yields a new AsyncSession, commits
    on clean exit, and always closes the session in the finally block.

    Yields:
        AsyncSession: A fresh database session bound to the current request.

    Raises:
        Any exception raised during session operations is propagated to the
        caller (typically the global exception middleware in main.py).
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
