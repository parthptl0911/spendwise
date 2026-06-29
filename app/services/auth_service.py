"""
app/services/auth_service.py

Authentication service for SpendWise.

Handles all authentication business logic:
  - User registration (uniqueness check, password hashing)
  - User login (credential verification, token generation, login history)
  - Token refresh
  - Logout
  - Fetching current user profile

Business rules enforced here:
  - Duplicate username or email → ConflictException (USER_ALREADY_EXISTS)
  - Invalid credentials or inactive user → UnauthorizedException (INVALID_CREDENTIALS)
  - Invalid/expired refresh token → UnauthorizedException (INVALID_TOKEN)
  - Login history is ALWAYS recorded, regardless of outcome

Architecture: Services never call ORM or Session directly.
              All DB access goes through user_repository.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfile,
)
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.exceptions.exceptions import ConflictException, UnauthorizedException
from app.models.login_history import LoginStatus
from app.models.user import User
from app.repositories.user_repository import user_repository


class AuthService:
    """Service handling all authentication business logic.

    Delegates all database access to user_repository.
    Does not import or use SQLAlchemy ORM calls directly.
    """

    async def register(
        self,
        db: AsyncSession,
        data: RegisterRequest,
    ) -> User:
        """Register a new user account.

        Flow:
          1. Check uniqueness of email and username.
          2. Hash the password with bcrypt.
          3. Persist the new user via user_repository.

        Args:
            db:   The active async database session.
            data: The validated RegisterRequest payload.

        Returns:
            The newly created User ORM instance.

        Raises:
            ConflictException: If email or username is already registered.
        """
        # Check for duplicate email
        existing_email = await user_repository.get_by_email(db, data.email)
        if existing_email:
            raise ConflictException(
                message="An account with this email address already exists.",
                error_code="USER_ALREADY_EXISTS",
            )

        # Check for duplicate username
        existing_username = await user_repository.get_by_username(db, data.username)
        if existing_username:
            raise ConflictException(
                message="This username is already taken.",
                error_code="USER_ALREADY_EXISTS",
            )

        # Hash password and create user
        password_hash = hash_password(data.password)
        user = await user_repository.create(
            db,
            username=data.username,
            email=data.email,
            password_hash=password_hash,
        )
        return user

    async def login(
        self,
        db: AsyncSession,
        data: LoginRequest,
        ip_address: str | None = None,
        device: str | None = None,
        browser: str | None = None,
    ) -> TokenResponse:
        """Authenticate a user and return JWT tokens.

        Flow:
          1. Look up user by username.
          2. Verify password and active status.
          3. Record login history (always — both success and failure).
          4. Generate access + refresh tokens.

        Args:
            db:         The active async database session.
            data:       The validated LoginRequest payload.
            ip_address: Client IP address for login history.
            device:     Device info for login history.
            browser:    Browser info for login history.

        Returns:
            TokenResponse containing access_token and refresh_token.

        Raises:
            UnauthorizedException: If credentials are invalid or account is inactive.
        """
        user = await user_repository.get_by_username(db, data.username)

        # Validate credentials — deliberately vague error to prevent username enumeration
        if not user or not verify_password(data.password, user.password_hash) or not user.is_active:
            # Record failed login attempt (user_id may be None if username unknown)
            await user_repository.create_login_history(
                db,
                user_id=user.id if user else None,
                status=LoginStatus.FAILED,
                ip_address=ip_address,
                device=device,
                browser=browser,
            )
            raise UnauthorizedException(
                message="Invalid username or password.",
                error_code="INVALID_CREDENTIALS",
            )

        # Record successful login
        await user_repository.create_login_history(
            db,
            user_id=user.id,
            status=LoginStatus.SUCCESS,
            ip_address=ip_address,
            device=device,
            browser=browser,
        )

        # Generate tokens
        access_token = create_access_token(
            subject=str(user.id),
            role=user.role.value,
            settings=settings,
        )
        refresh_token = create_refresh_token(
            subject=str(user.id),
            settings=settings,
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh_token(self, data: RefreshRequest) -> TokenResponse:
        """Issue a new access token using a valid refresh token.

        Flow:
          1. Decode and verify the refresh token.
          2. Confirm token type is "refresh".
          3. Issue a new access token.

        Note: This is a stateless operation — no DB access needed.

        Args:
            data: The validated RefreshRequest payload.

        Returns:
            TokenResponse with a new access_token and the same refresh_token.

        Raises:
            UnauthorizedException: If the refresh token is invalid or expired.
        """
        payload = decode_token(data.refresh_token, settings)

        # Ensure the token is specifically a refresh token
        if payload.get("type") != "refresh":
            raise UnauthorizedException(
                message="Invalid token type.",
                error_code="INVALID_TOKEN",
            )

        subject = payload.get("sub")
        if not subject:
            raise UnauthorizedException(
                message="Token is missing required claims.",
                error_code="INVALID_TOKEN",
            )

        # Re-use the same refresh token; issue a new access token
        # Note: role is not stored in refresh tokens — a DB lookup would be needed
        # for role refresh. For now, issue without role (role comes from next login).
        # In production, consider looking up the user to refresh role.
        new_access_token = create_access_token(
            subject=subject,
            role="USER",   # Minimal role; will be overridden on next full login
            settings=settings,
        )

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=data.refresh_token,
        )

    async def logout(self, db: AsyncSession, user: User) -> None:
        """Log out the current user.

        In a stateless JWT system, logout is a no-op server-side unless a
        token denylist is implemented. This method exists as an extension
        point for future token revocation logic.

        Args:
            db:   The active async database session.
            user: The currently authenticated user.
        """
        # Extension point: add token to a denylist / update last_logout timestamp
        # For now, client-side token disposal handles logout.
        pass

    async def get_me(self, user: User) -> UserProfile:
        """Return the public profile of the currently authenticated user.

        Args:
            user: The User ORM instance from the get_current_user dependency.

        Returns:
            UserProfile schema (excludes password_hash).
        """
        return UserProfile.model_validate(user)


# Module-level singleton
auth_service = AuthService()
