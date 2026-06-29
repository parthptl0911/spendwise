"""
create_admin.py — One-time script to create an ADMIN user directly in the DB.

Usage:
    .\.env\Scripts\python.exe create_admin.py

Credentials created:
    username: admin
    password: Admin@123
    email:    admin@spendwise.com
    role:     ADMIN
"""
import asyncio
import uuid
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Load env config
from app.core.config import settings
from app.models.user import User, UserRole
from app.models.base import Base

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@123"
ADMIN_EMAIL    = "admin@spendwise.com"
ADMIN_FULLNAME = "System Admin"


async def create_admin():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        # Create tables if they don't exist yet
        await conn.run_sync(Base.metadata.create_all)

    async with async_session() as session:
        from sqlalchemy import select
        result = await session.execute(
            select(User).where(User.username == ADMIN_USERNAME)
        )
        existing = result.scalar_one_or_none()

        if existing:
            print(f"[!] Admin user '{ADMIN_USERNAME}' already exists.")
            print(f"    Username : {ADMIN_USERNAME}")
            print(f"    Password : {ADMIN_PASSWORD}")
            print(f"    Role     : {existing.role}")
            return

        admin = User(
            id=uuid.uuid4(),
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password_hash=pwd_context.hash(ADMIN_PASSWORD),
            full_name=ADMIN_FULLNAME,
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(admin)
        await session.commit()
        print("✅ Admin user created successfully!")
        print(f"   Username : {ADMIN_USERNAME}")
        print(f"   Password : {ADMIN_PASSWORD}")
        print(f"   Email    : {ADMIN_EMAIL}")
        print(f"   Role     : ADMIN")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_admin())
