# Implementation Plan: SpendWise Backend

## Overview

Full-stack FastAPI + PostgreSQL expense management backend implemented across 15 sequential phases.
Each phase builds on the previous. Architecture enforces strict layer isolation: Router → Service → Repository → Database.
All code uses `async def`, `AsyncSession`, Pydantic V2, and the custom exception hierarchy throughout.

---

## Tasks

- [x] 1. Phase 1 — Environment, Config, and Database Foundation
  - [x] 1.1 Create `requirements.txt` with all pinned runtime dependencies
    - Pin exact versions for: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `asyncpg`, `alembic`, `pydantic`, `pydantic-settings`, `python-jose[cryptography]`, `passlib[bcrypt]`, `bcrypt`, `python-multipart`, `email-validator`, `pytest`, `pytest-asyncio`, `httpx`, `aiosqlite`, `pandas`, `openpyxl`, `python-dotenv`, `loguru`, `hypothesis`, `pytest-cov`
    - Use `==` pinned versions; no open ranges
    - _Requirements: 1.4_

  - [x] 1.2 Create `.env` template file with all required variables
    - Include: `DATABASE_URL`, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `DEBUG`
    - Populate with safe placeholder values (no real secrets)
    - _Requirements: 1.2, 1.3_

  - [x] 1.3 Create `app/__init__.py` (empty package marker)
    - _Requirements: 1.1_

  - [x] 1.4 Implement `app/core/config.py` — pydantic-settings `Settings` class
    - Define `Settings(BaseSettings)` with fields: `DATABASE_URL`, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `APP_NAME`, `DEBUG`
    - Add `SettingsConfigDict(env_file=".env")` and a module-level `settings = Settings()` singleton
    - Add `configure_logging()` function using Loguru: `logs/application.log` with 10 MB rotation, 30-day retention, zip compression, `enqueue=True`; also add stdout handler
    - Add docstring to the class
    - _Requirements: 1.2, 1.3, 12.1_

  - [x] 1.5 Implement `app/core/security.py` — password hashing and JWT utilities
    - Implement `hash_password(password: str) -> str` using bcrypt via `passlib.CryptContext`
    - Implement `verify_password(plain: str, hashed: str) -> bool`
    - Implement `create_access_token(subject: str, role: str, settings: Settings) -> str` with `exp` derived from `ACCESS_TOKEN_EXPIRE_MINUTES`
    - Implement `create_refresh_token(subject: str, settings: Settings) -> str` with `exp` derived from `REFRESH_TOKEN_EXPIRE_DAYS`
    - Implement `decode_token(token: str, settings: Settings) -> dict` — raises `UnauthorizedException(error_code="INVALID_TOKEN")` on `JWTError`
    - All functions fully type-annotated with docstrings
    - _Requirements: 3.3, 3.6, 3.10_

  - [x] 1.6 Implement `app/database/engine.py` — async SQLAlchemy engine
    - Create `create_async_engine` instance using `DATABASE_URL` from `settings` (asyncpg driver)
    - Create `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`
    - Add module-level docstring and type annotations
    - _Requirements: 1.1, 2.8_

  - [x] 1.7 Implement `app/database/session.py` — `get_db` async dependency
    - Implement `get_db() -> AsyncGenerator[AsyncSession, None]` that yields an `AsyncSession` and calls `session.close()` in a `finally` block
    - Add docstring
    - _Requirements: 1.1, 2.8_

  - [x] 1.8 Set up Alembic — `alembic.ini` and `alembic/env.py`
    - Run `alembic init alembic` (or create files manually) to produce `alembic.ini`
    - Edit `alembic/env.py` to import `Base` from `app/models/base.py` and set `target_metadata = Base.metadata`
    - Configure async migration support using `run_async_migrations` pattern
    - Set `sqlalchemy.url` to read from `settings.DATABASE_URL` at runtime
    - _Requirements: 1.5_

- [x] 2. Phase 2 — Models and Schemas
  - [x] 2.1 Implement `app/models/base.py` — `Base` and `TimestampMixin`
    - Define `Base(DeclarativeBase)` with no extra columns
    - Define `TimestampMixin` with `created_at: Mapped[datetime]` (`server_default=func.now()`) and `updated_at: Mapped[datetime]` (`onupdate=func.now()`)
    - Add docstring on `TimestampMixin`
    - _Requirements: 2.1, 2.8_

  - [x] 2.2 Implement `app/models/user.py` — `UserRole` enum and `User` model
    - Define `UserRole(str, enum.Enum)` with `USER`, `MANAGER`, `ADMIN`
    - Define `User(Base, TimestampMixin)` with columns per Requirement 2.1: `id` (UUID PK), `username`, `email`, `password_hash`, `role`, `is_active`
    - Add relationships: `login_history`, `categories`, `expenses`, `budgets`
    - Add class docstring
    - _Requirements: 2.1, 2.8_

  - [x] 2.3 Implement `app/models/login_history.py` — `LoginStatus` enum and `LoginHistory` model
    - Define `LoginStatus(str, enum.Enum)` with `SUCCESS`, `FAILED`
    - Define `LoginHistory(Base)` with columns: `id`, `user_id` (FK), `login_time`, `ip_address`, `device`, `browser`, `status`
    - Add `user` relationship back to `User`
    - Add class docstring
    - _Requirements: 2.2, 2.8_

  - [x] 2.4 Implement `app/models/category.py` — `Category` model
    - Define `Category(Base)` with columns: `id`, `user_id` (FK), `name`, `description`, `is_active`
    - Add relationships: `user`, `expenses`, `budgets`
    - Add class docstring
    - _Requirements: 2.3, 2.8_

  - [x] 2.5 Implement `app/models/expense.py` — `ExpenseStatus` enum and `Expense` model
    - Define `ExpenseStatus(str, enum.Enum)` with `PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `COMPLETED`
    - Define `Expense(Base, TimestampMixin)` with all columns per Requirement 2.4
    - Add relationships: `user`, `category`, `approval` (uselist=False), `recurring_config` (uselist=False)
    - Add class docstring
    - _Requirements: 2.4, 2.8_

  - [x] 2.6 Implement `app/models/budget.py` — `Budget` model with `UniqueConstraint`
    - Define `Budget(Base)` with columns: `id`, `user_id`, `category_id`, `monthly_limit`, `month`, `year`, `spent_amount`, `remaining_amount`
    - Add `__table_args__` with `UniqueConstraint("user_id", "category_id", "month", "year", name="uq_budget_period")`
    - Add `user` and `category` relationships
    - Add class docstring
    - _Requirements: 2.5, 2.8_

  - [x] 2.7 Implement `app/models/recurring_expense.py` — `RecurringFrequency` enum and `RecurringExpense` model
    - Define `RecurringFrequency(str, enum.Enum)` with `WEEKLY`, `MONTHLY`
    - Define `RecurringExpense(Base)` with columns: `id`, `expense_id` (FK, unique), `frequency`, `next_run_date`, `last_run_date` (nullable)
    - Add `expense` relationship
    - Add class docstring
    - _Requirements: 2.6, 2.8_

  - [x] 2.8 Implement `app/models/approval.py` — `ApprovalStatus` enum and `Approval` model
    - Define `ApprovalStatus(str, enum.Enum)` with `PENDING`, `APPROVED`, `REJECTED`
    - Define `Approval(Base)` with columns: `id`, `expense_id` (FK, unique), `approver_id` (FK, nullable), `status`, `rejection_reason`, `approved_at` (nullable), `created_at`
    - Add `expense` and `approver` relationships
    - Add class docstring
    - _Requirements: 2.7, 2.8_

  - [x] 2.9 Implement `app/schemas/common.py` — shared response schemas
    - Define `SuccessResponse(BaseModel)` with `success: bool = True`, `message: str`
    - Define `ErrorResponse(BaseModel)` with `success: bool = False`, `message: str`, `error_code: str`; add `json_schema_extra` example
    - Define `PaginatedResponse(BaseModel, Generic[T])` with `items: list[T]`, `total: int`, `page: int`, `page_size: int`
    - Add docstrings on all classes
    - _Requirements: 11.3, 11.5_

  - [x] 2.10 Implement `app/schemas/pagination.py` — `PaginationParams`
    - Define `PaginationParams` as a Pydantic model or dataclass with `page: int = 1`, `page_size: int = 20` (capped at 100)
    - Add docstring
    - _Requirements: 6.2_

  - [x] 2.11 Generate Alembic initial migration
    - Run `alembic revision --autogenerate -m "initial_schema"` after all models are defined
    - Review generated migration to confirm all tables, columns, constraints, and enums are correct
    - Run `alembic upgrade head` against a dev PostgreSQL database to verify it applies cleanly
    - _Requirements: 1.5, 2.1–2.7_

- [x] 3. Phase 3 — Authentication
  - [x] 3.1 Implement `app/exceptions/exceptions.py` — full custom exception hierarchy
    - Define `BaseAppException(Exception)` with `__init__(status_code, message, error_code)`
    - Define subclasses: `NotFoundException` (404, "NOT_FOUND"), `ValidationException` (422, "VALIDATION_ERROR"), `UnauthorizedException` (401, "UNAUTHORIZED"), `ForbiddenException` (403, "FORBIDDEN"), `ConflictException` (400, "CONFLICT"), `ApprovalException` (400, configurable error_code), `BudgetExceededException` (400, "BUDGET_EXCEEDED")
    - Add docstrings on every class
    - _Requirements: 11.1_

  - [x] 3.2 Implement `app/api/auth/schemas.py` — auth request/response schemas
    - Define `RegisterRequest` with `username: str`, `email: EmailStr`, `password: str` (min_length=8)
    - Define `LoginRequest` with `username: str`, `password: str`
    - Define `TokenResponse` with `access_token: str`, `refresh_token: str`, `token_type: str = "bearer"`
    - Define `RefreshRequest` with `refresh_token: str`
    - Define `UserProfile` with `id: UUID`, `username: str`, `email: str`, `role: UserRole`, `is_active: bool`, `created_at: datetime`; `model_config = ConfigDict(from_attributes=True)`
    - Add `json_schema_extra` examples on all schemas; add docstrings
    - _Requirements: 3.1, 14.4_

  - [x] 3.3 Implement `app/repositories/user_repository.py`
    - Implement `async def get_by_id(db, user_id: UUID) -> User | None`
    - Implement `async def get_by_email(db, email: str) -> User | None`
    - Implement `async def get_by_username(db, username: str) -> User | None`
    - Implement `async def create(db, **kwargs) -> User`
    - Implement `async def update(db, user: User, **kwargs) -> User`
    - Implement `async def list_all(db) -> list[User]`
    - No business logic; only ORM `select`, `add`, `flush`, `refresh` calls
    - Add class and method docstrings
    - _Requirements: 3.1, 4.1_

  - [x] 3.4 Implement `app/services/auth_service.py`
    - Implement `async def register(db, data: RegisterRequest) -> User` — check uniqueness via `user_repository`; raise `ConflictException("USER_ALREADY_EXISTS")` on duplicate; hash password; call `user_repository.create`
    - Implement `async def login(db, data: LoginRequest, request_meta: dict) -> TokenResponse` — verify credentials; record `LoginHistory`; raise `UnauthorizedException("INVALID_CREDENTIALS")` on failure; generate both tokens via `security`
    - Implement `async def refresh_token(data: RefreshRequest) -> TokenResponse` — call `decode_token`; return new access token
    - Implement `async def logout(db, user: User) -> None`
    - Implement `async def get_me(user: User) -> UserProfile`
    - Service calls repository; no ORM queries directly
    - Add class and method docstrings
    - _Requirements: 3.1–3.10_

  - [x] 3.5 Implement `app/dependencies/auth.py` — FastAPI auth dependencies
    - Implement `async def get_current_user(token, db) -> User` — decode JWT via `decode_token`; load user via `user_repository.get_by_id`; raise `UnauthorizedException` if not found or inactive
    - Implement `async def require_manager(current_user) -> User` — raise `ForbiddenException` if `role not in {MANAGER, ADMIN}`
    - Implement `async def require_admin(current_user) -> User` — raise `ForbiddenException` if `role != ADMIN`
    - Use `OAuth2PasswordBearer(tokenUrl="/auth/login")`
    - Add docstrings
    - _Requirements: 4.1, 4.5, 4.6_

  - [x] 3.6 Implement `app/api/auth/router.py`
    - `POST /auth/register` → `auth_service.register`; `response_model=UserProfile`, status 201
    - `POST /auth/login` → `auth_service.login`; `response_model=TokenResponse`, status 200
    - `POST /auth/refresh` → `auth_service.refresh_token`; `response_model=TokenResponse`
    - `POST /auth/logout` → `auth_service.logout`; `response_model=SuccessResponse`; requires `get_current_user`
    - `GET /auth/me` → `auth_service.get_me`; `response_model=UserProfile`; requires `get_current_user`
    - Add `summary`, `description`, `tags=["Auth"]`, and HTTP status codes on every route
    - No business logic in router
    - _Requirements: 3.1–3.10, 14.1, 14.3_

- [x] 4. Phase 4 — Users (Admin CRUD)
  - [x] 4.1 Implement `app/api/users/schemas.py`
    - Define `UserResponse` with all public user fields (no `password_hash`); `from_attributes=True`
    - Define `UserUpdateRequest` with optional `username`, `email`, `role`, `is_active`
    - Add `json_schema_extra` examples; add docstrings
    - _Requirements: 4.4, 14.4_

  - [x] 4.2 Implement `app/services/user_service.py`
    - Implement `async def get_all(db) -> list[User]` — calls `user_repository.list_all`
    - Implement `async def get_by_id(db, user_id: UUID) -> User` — calls repository; raises `NotFoundException` if missing
    - Implement `async def update_user(db, user_id: UUID, data: UserUpdateRequest) -> User`
    - Implement `async def delete_user(db, user_id: UUID) -> None`
    - No ORM queries; delegates to `user_repository`; add class docstring
    - _Requirements: 4.4_

  - [x] 4.3 Implement `app/api/users/router.py`
    - `GET /users` → `user_service.get_all`; `response_model=list[UserResponse]`; requires `require_admin`
    - `GET /users/{id}` → `user_service.get_by_id`; `response_model=UserResponse`; requires `require_admin`
    - `PUT /users/{id}` → `user_service.update_user`; `response_model=UserResponse`; requires `require_admin`
    - `DELETE /users/{id}` → `user_service.delete_user`; `response_model=SuccessResponse`; requires `require_admin`
    - Add `summary`, `description`, `tags=["Users"]` on every route
    - _Requirements: 4.4, 14.1, 14.3_

- [x] 5. Phase 5 — Categories
  - [x] 5.1 Implement `app/api/categories/schemas.py`
    - Define `CategoryCreate` with `name: str` (min 1, max 100), `description: str | None`
    - Define `CategoryUpdate` with all fields optional
    - Define `CategoryResponse` with all columns + `from_attributes=True`
    - Add `json_schema_extra` examples; docstrings
    - _Requirements: 5.1, 14.4_

  - [x] 5.2 Implement `app/repositories/category_repository.py`
    - Implement `async def create(db, user_id, name, description) -> Category`
    - Implement `async def get_by_id(db, category_id: UUID) -> Category | None`
    - Implement `async def list_active_by_user(db, user_id: UUID) -> list[Category]` — filters `is_active=True`
    - Implement `async def update(db, category: Category, **kwargs) -> Category`
    - Implement `async def soft_delete(db, category: Category) -> Category` — sets `is_active=False`
    - No business logic; add docstrings
    - _Requirements: 5.1–5.6_

  - [x] 5.3 Implement `app/services/category_service.py`
    - Implement `create_category`, `get_categories`, `get_category`, `update_category`, `delete_category`
    - `get_category` raises `NotFoundException` if category not found or `user_id` does not match
    - Delegates all DB operations to `category_repository`
    - Add class and method docstrings
    - _Requirements: 5.1–5.6_

  - [ ] 5.4 Implement `app/api/categories/router.py`
    - `POST /categories` → `category_service.create_category`; `response_model=CategoryResponse`, status 201
    - `GET /categories` → `category_service.get_categories`; `response_model=list[CategoryResponse]`
    - `GET /categories/{id}` → `category_service.get_category`; `response_model=CategoryResponse`
    - `PUT /categories/{id}` → `category_service.update_category`; `response_model=CategoryResponse`
    - `DELETE /categories/{id}` → `category_service.delete_category`; `response_model=SuccessResponse`
    - All routes require `get_current_user`; add `tags=["Categories"]`, summary, description
    - _Requirements: 5.1–5.6, 14.1, 14.3_

- [ ] 6. Phase 6 — Expenses
  - [x] 6.1 Implement `app/utils/pagination.py` — offset/limit helpers
    - Implement `def get_offset(page: int, page_size: int) -> int`
    - Implement `def paginate_query(query, page, page_size)` returning sliced SQLAlchemy query
    - Add docstrings
    - _Requirements: 6.2_

  - [ ] 6.2 Implement `app/utils/date_utils.py` — `compute_next_run_date`
    - Implement `def compute_next_run_date(from_date: date, frequency: RecurringFrequency) -> date`
    - `WEEKLY` → `from_date + timedelta(days=7)`; `MONTHLY` → `from_date + relativedelta(months=1)` (use `dateutil`)
    - Add docstring
    - _Requirements: 9.1, 9.3_

  - [ ] 6.3 Implement `app/api/expenses/schemas.py`
    - Define `ExpenseCreate` with all required fields, `amount > 0` validator, optional `frequency` (required when `is_recurring=True`); add `model_validator` for recurring consistency
    - Define `ExpenseUpdate` with all fields optional
    - Define `ExpenseResponse` with all columns + `from_attributes=True`
    - Define `ExpenseFilters` for query params: `category_id`, `start_date`, `end_date`, `status`, `tag`, `page`, `page_size`, `sort_by`, `sort_order`
    - Add `json_schema_extra` examples; docstrings
    - _Requirements: 6.1, 6.2, 6.8, 14.4_

  - [ ] 6.4 Implement `app/repositories/expense_repository.py`
    - Implement `async def create(db, **kwargs) -> Expense`
    - Implement `async def get_by_id(db, expense_id: UUID) -> Expense | None`
    - Implement `async def list_with_filters(db, filters: ExpenseFilters, user_id: UUID | None) -> tuple[list[Expense], int]` — apply all filter predicates, pagination, sort
    - Implement `async def update(db, expense: Expense, **kwargs) -> Expense`
    - Implement `async def delete(db, expense: Expense) -> None`
    - Implement `async def get_by_user(db, user_id: UUID) -> list[Expense]`
    - No business logic; add docstrings
    - _Requirements: 6.1–6.7_

  - [ ] 6.5 Implement `app/services/expense_service.py`
    - Implement `async def create_expense(db, user, data: ExpenseCreate) -> Expense`:
      - Validate category ownership (raise `NotFoundException` if not found/owned)
      - Call `budget_service.validate_budget` (raises `BudgetExceededException`)
      - Determine `status`: `PENDING_APPROVAL` if `amount > 5000`, else `COMPLETED`
      - Persist expense via `expense_repository.create`
      - If `status == PENDING_APPROVAL`, create approval record via `approval_repository.create`
      - If `status == COMPLETED` and budget exists, call `budget_service.increment_spent`
      - If `is_recurring`, create `RecurringExpense` with `next_run_date` via `date_utils.compute_next_run_date`
    - Implement `async def get_expenses(db, user, filters) -> PaginatedResponse`
    - Implement `async def get_expense(db, user, expense_id) -> Expense` — enforce ownership/role
    - Implement `async def update_expense(db, user, expense_id, data) -> Expense` — re-run budget + approval logic
    - Implement `async def delete_expense(db, user, expense_id) -> None` — enforce ownership/ADMIN role
    - Service delegates all DB calls to repositories; add class and method docstrings
    - _Requirements: 6.1–6.8, 7.1, 7.7, 8.4–8.6, 9.1_

  - [ ] 6.6 Implement `app/api/expenses/router.py`
    - `POST /expenses` → `expense_service.create_expense`; `response_model=ExpenseResponse`, status 201
    - `GET /expenses` → `expense_service.get_expenses`; `response_model=PaginatedResponse[ExpenseResponse]`; inject `ExpenseFilters` from query
    - `GET /expenses/{id}` → `expense_service.get_expense`; `response_model=ExpenseResponse`
    - `PUT /expenses/{id}` → `expense_service.update_expense`; `response_model=ExpenseResponse`
    - `DELETE /expenses/{id}` → `expense_service.delete_expense`; `response_model=SuccessResponse`
    - All routes require `get_current_user`; add `tags=["Expenses"]`, summary, description
    - _Requirements: 6.1–6.8, 14.1, 14.3_

- [ ] 7. Phase 7 — Budgets
  - [ ] 7.1 Implement `app/api/budgets/schemas.py`
    - Define `BudgetCreate` with `category_id`, `monthly_limit > 0`, `month` (1–12), `year`
    - Define `BudgetUpdate` with optional `monthly_limit`
    - Define `BudgetResponse` with all columns; `from_attributes=True`
    - Add `json_schema_extra` examples; docstrings
    - _Requirements: 8.1, 14.4_

  - [ ] 7.2 Implement `app/repositories/budget_repository.py`
    - Implement `async def create(db, **kwargs) -> Budget`
    - Implement `async def get_by_id(db, budget_id: UUID) -> Budget | None`
    - Implement `async def get_by_user(db, user_id: UUID) -> list[Budget]`
    - Implement `async def get_for_period(db, user_id, category_id, month, year) -> Budget | None`
    - Implement `async def update(db, budget: Budget, **kwargs) -> Budget`
    - Implement `async def increment_spent(db, budget: Budget, amount: Decimal) -> Budget` — adds to `spent_amount`, subtracts from `remaining_amount`
    - No business logic; add docstrings
    - _Requirements: 8.1–8.7_

  - [ ] 7.3 Implement `app/services/budget_service.py`
    - Implement `async def create_budget(db, user, data: BudgetCreate) -> Budget` — persist; set `remaining_amount = monthly_limit`
    - Implement `async def get_budgets(db, user) -> list[Budget]`
    - Implement `async def validate_budget(db, user_id, category_id, month, year, amount) -> None` — fetch budget for period; if exists and `spent_amount + amount > monthly_limit`, raise `BudgetExceededException`
    - Implement `async def increment_spent(db, budget, amount) -> Budget` — calls `budget_repository.increment_spent`
    - Implement `async def update_budget(db, user, budget_id, data) -> Budget` — update `monthly_limit`; recalculate `remaining_amount = monthly_limit - spent_amount`
    - Add class and method docstrings
    - _Requirements: 8.1–8.7_

  - [ ] 7.4 Implement `app/api/budgets/router.py`
    - `POST /budgets` → `budget_service.create_budget`; `response_model=BudgetResponse`, status 201
    - `GET /budgets` → `budget_service.get_budgets`; `response_model=list[BudgetResponse]`
    - `GET /budgets/{id}` → `budget_service.get_by_id`; `response_model=BudgetResponse`
    - `PUT /budgets/{id}` → `budget_service.update_budget`; `response_model=BudgetResponse`
    - All routes require `get_current_user`; add `tags=["Budgets"]`, summary, description
    - _Requirements: 8.1–8.7, 14.1, 14.3_

- [ ] 8. Phase 8 — Approvals
  - [ ] 8.1 Implement `app/api/approvals/schemas.py`
    - Define `ApprovalResponse` with all approval columns + nested expense reference; `from_attributes=True`
    - Define `ApprovalActionRequest` with `status: ApprovalStatus` and `rejection_reason: str | None`; add validator that requires `rejection_reason` when `status == REJECTED`
    - Add `json_schema_extra` examples; docstrings
    - _Requirements: 7.2–7.6, 14.4_

  - [ ] 8.2 Implement `app/repositories/approval_repository.py`
    - Implement `async def create(db, expense_id: UUID) -> Approval`
    - Implement `async def get_by_id(db, approval_id: UUID) -> Approval | None`
    - Implement `async def get_pending(db) -> list[Approval]` — filters `status == PENDING`
    - Implement `async def update_status(db, approval, status, approver_id, rejection_reason, approved_at) -> Approval`
    - Implement `async def get_by_expense_id(db, expense_id: UUID) -> Approval | None`
    - No business logic; add docstrings
    - _Requirements: 7.1–7.6_

  - [ ] 8.3 Implement `app/services/approval_service.py`
    - Implement `async def create_approval(db, expense_id: UUID) -> Approval` — calls `approval_repository.create`
    - Implement `async def get_pending_approvals(db) -> list[Approval]`
    - Implement `async def process_action(db, approver, approval_id, action: ApprovalActionRequest) -> Approval`:
      - Fetch approval; raise `NotFoundException` if missing
      - If `action.status == REJECTED` and no reason, raise `ApprovalException("REJECTION_REASON_REQUIRED")`
      - Update approval status via repository
      - Update linked expense status to `APPROVED` or `REJECTED` via `expense_repository.update`
      - Log action at INFO level
    - Add class and method docstrings
    - _Requirements: 7.2–7.6_

  - [ ] 8.4 Implement `app/api/approvals/router.py`
    - `GET /approvals` → `approval_service.get_pending_approvals`; `response_model=list[ApprovalResponse]`; requires `require_manager`
    - `PUT /approvals/{id}` → `approval_service.process_action`; `response_model=ApprovalResponse`; requires `require_manager`
    - Add `tags=["Approvals"]`, summary, description on every route
    - _Requirements: 7.2–7.6, 14.1, 14.3_

- [ ] 9. Phase 9+10 — Reports and CSV Export
  - [ ] 9.1 Implement `app/api/reports/schemas.py`
    - Define `ReportFilters` for query params: `username: str | None`, `category_id: UUID | None`, `start_date: date | None`, `end_date: date | None`
    - Define `BreakdownItem` with `label: str`, `amount: Decimal`, `count: int`
    - Define `ReportResponse` with `total_amount: Decimal`, `total_count: int`, `by_category: list[BreakdownItem]`, `by_user: list[BreakdownItem]`, `by_month: list[BreakdownItem]`
    - Add `json_schema_extra` examples; docstrings
    - _Requirements: 10.1–10.5, 14.4_

  - [ ] 9.2 Implement `app/repositories/report_repository.py`
    - Implement `async def get_expenses_for_report(db, filters: ReportFilters) -> list[Expense]` — apply all filter predicates
    - Implement `async def aggregate_by_category(db, filters) -> list[BreakdownItem]` — GROUP BY category
    - Implement `async def aggregate_by_user(db, filters) -> list[BreakdownItem]` — GROUP BY user
    - Implement `async def aggregate_by_month(db, filters) -> list[BreakdownItem]` — GROUP BY month/year
    - No business logic; add docstrings
    - _Requirements: 10.1, 10.2_

  - [ ] 9.3 Implement `app/utils/csv_utils.py` — CSV stream generator
    - Implement `def generate_csv_stream(expenses: list[Expense]) -> Generator[str, None, None]` using stdlib `csv.DictWriter` into `io.StringIO`
    - Fields: `id`, `title`, `amount`, `expense_date`, `category`, `user`, `status`, `tag`, `payment_method`, `created_at`
    - Add docstring
    - _Requirements: 10.3_

  - [ ] 9.4 Implement `app/services/report_service.py`
    - Implement `async def get_analytics(db, filters: ReportFilters) -> ReportResponse`:
      - Fetch aggregations via `report_repository`; sum totals
      - If no data, return zeros and empty lists (per Requirement 10.5)
    - Implement `async def export_csv(db, filters: ReportFilters) -> StreamingResponse`:
      - Fetch expenses via `report_repository.get_expenses_for_report`
      - Use `csv_utils.generate_csv_stream` to produce content
      - Return `StreamingResponse(content, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="expenses_export.csv"'})`
    - Add class and method docstrings
    - _Requirements: 10.1–10.5_

  - [ ] 9.5 Implement `app/api/reports/router.py`
    - `GET /reports` → `report_service.get_analytics`; `response_model=ReportResponse`; requires `require_manager`
    - `GET /reports/export` → `report_service.export_csv`; returns `StreamingResponse`; requires `require_manager`
    - Add `tags=["Reports"]`, summary, description
    - _Requirements: 10.1–10.5, 14.1, 14.3_

- [ ] 10. Phase 11+12 — Logging and Middleware
  - [ ] 10.1 Implement `middleware/logging_middleware.py` — `RequestLoggingMiddleware`
    - Extend `BaseHTTPMiddleware`
    - In `dispatch`: generate `request_id = str(uuid.uuid4())`; attach to `request.state.request_id`
    - Log `→ {method} {path}` at INFO before calling `call_next`
    - After response: log `← {status_code} {method} {path} [{duration_ms:.1f}ms]`
    - Set `response.headers["X-Request-ID"] = request_id`
    - Add class docstring
    - _Requirements: 12.5, 12.6, 13.1, 13.3_

  - [ ] 10.2 Implement `middleware/exception_middleware.py` — `ExceptionMiddleware`
    - Extend `BaseHTTPMiddleware`
    - In `dispatch`: wrap `call_next` in `try/except Exception`
    - On exception: log full traceback at ERROR level (including `request_id` from state)
    - Return `JSONResponse(500, {"success": False, "message": "Internal server error.", "error_code": "INTERNAL_ERROR"})`
    - Add class docstring
    - _Requirements: 11.2, 13.2_

  - [ ] 10.3 Implement `main.py` — application entry point
    - Create `FastAPI(title="SpendWise API", version="1.0.0")` app instance
    - Call `configure_logging()` from `app/core/config.py`
    - Register middleware in order: `app.add_middleware(ExceptionMiddleware)` first, then `app.add_middleware(RequestLoggingMiddleware)`
    - Include all routers with prefixes and tags: `/auth`, `/categories`, `/expenses`, `/budgets`, `/approvals`, `/reports`, `/users`
    - Register global exception handlers for `BaseAppException`, `RequestValidationError`, and bare `Exception`
    - Add module-level docstring
    - _Requirements: 1.6, 13.4_

- [ ] 11. Checkpoint — Core Build Verification
  - Ensure all modules import cleanly (`python -m py_compile` or `ruff check`)
  - Run `alembic upgrade head` against the dev database and confirm no migration errors
  - Start the server with `uvicorn main:app --reload` and verify `/docs` loads and `/openapi.json` is accessible
  - Confirm `X-Request-ID` header appears on every response
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 12. Phase 13 — Testing
  - [ ] 12.1 Implement `tests/conftest.py` — test fixtures
    - Implement `engine` fixture (`scope="session"`) using `sqlite+aiosqlite:///:memory:`; create all tables via `Base.metadata.create_all`
    - Implement `db_session` fixture that yields an `AsyncSession` and rolls back after each test
    - Implement `client` fixture that overrides `get_db` dependency with `db_session`
    - Implement `user_token`, `manager_token`, `admin_token` fixtures (register + login sequences)
    - Add docstrings on all fixtures
    - _Requirements: 15.1, 15.8_

  - [ ] 12.2 Implement `tests/test_auth.py`
    - `test_register_success` — positive, verify UserProfile returned, no `password_hash`
    - `test_register_duplicate_email_returns_400` — negative, `error_code: USER_ALREADY_EXISTS`
    - `test_register_duplicate_username_returns_400` — negative
    - `test_login_success_returns_tokens` — positive, access + refresh tokens present
    - `test_login_invalid_password_returns_401` — negative, `INVALID_CREDENTIALS`
    - `test_login_always_writes_login_history` — both success and failure paths persist a `login_history` row
    - `test_refresh_valid_token` — positive round-trip
    - `test_refresh_invalid_token_returns_401` — negative
    - `test_logout_success` — positive
    - `test_get_me_with_valid_token` — positive, profile matches registration
    - `test_get_me_no_token_returns_401` — unauthorized
    - _Requirements: 15.1–15.4, 3.1–3.10_

  - [ ] 12.3 Implement `tests/test_users.py`
    - `test_admin_list_users` — ADMIN gets full list
    - `test_admin_get_user_by_id` — ADMIN can fetch specific user
    - `test_admin_update_user` — ADMIN can change role/active status
    - `test_admin_delete_user` — ADMIN can delete
    - `test_user_cannot_access_users_returns_403` — USER forbidden
    - `test_manager_cannot_access_users_returns_403` — MANAGER forbidden
    - `test_unauthenticated_returns_401` — no token
    - _Requirements: 15.1–15.4, 4.4_

  - [ ] 12.4 Implement `tests/test_categories.py`
    - `test_create_category_success` — positive, correct owner
    - `test_list_categories_returns_active_only` — soft-deleted categories excluded
    - `test_get_category_by_id_success` — positive
    - `test_get_category_not_found_returns_404` — wrong ID
    - `test_get_other_users_category_returns_404` — ownership check
    - `test_update_category_success` — positive
    - `test_delete_category_soft_deletes` — `is_active` becomes false, disappears from list
    - `test_unauthenticated_returns_401` — no token
    - _Requirements: 15.1–15.4, 5.1–5.6_

  - [ ] 12.5 Implement `tests/test_expenses.py`
    - `test_create_expense_success` — positive, `amount ≤ 5000`, status=COMPLETED
    - `test_create_expense_invalid_amount_returns_422` — amount=0
    - `test_create_expense_no_token_returns_401` — unauthorized
    - `test_create_expense_amount_exceeds_5000_pending_approval` — status=PENDING_APPROVAL, approval record exists
    - `test_list_expenses_filter_by_category` — filter correctness
    - `test_list_expenses_filter_by_date_range` — start_date/end_date filter
    - `test_list_expenses_user_sees_only_own` — role isolation
    - `test_list_expenses_manager_sees_all` — MANAGER scope
    - `test_get_expense_not_found_returns_404`
    - `test_update_expense_reruns_budget_and_approval` — updates trigger re-validation
    - `test_delete_expense_owner_success`
    - `test_delete_expense_other_user_returns_403`
    - _Requirements: 15.1–15.6, 6.1–6.8_

  - [ ] 12.6 Implement `tests/test_budgets.py`
    - `test_create_budget_success` — remaining_amount equals monthly_limit
    - `test_budget_exceeded_returns_400` — `BUDGET_EXCEEDED`, expense count unchanged
    - `test_budget_math_invariant` — after each expense, `remaining = limit - spent`
    - `test_update_budget_recalculates_remaining`
    - `test_budget_does_not_block_when_no_budget_exists`
    - `test_unauthenticated_returns_401`
    - _Requirements: 15.1–15.5, 8.1–8.7_

  - [ ] 12.7 Implement `tests/test_approvals.py`
    - `test_approve_expense_success` — status becomes APPROVED on both approval and expense records
    - `test_reject_expense_with_reason` — status REJECTED, reason stored
    - `test_reject_without_reason_returns_400` — `REJECTION_REASON_REQUIRED`
    - `test_user_cannot_approve_returns_403` — `FORBIDDEN`
    - `test_pending_only_returned_in_list` — pre-approved approvals not shown
    - `test_unauthenticated_returns_401`
    - _Requirements: 15.1–15.4, 7.1–7.6_

  - [ ] 12.8 Implement `tests/test_reports.py`
    - `test_get_reports_manager_success` — totals match sum of expenses
    - `test_get_reports_user_returns_403` — `FORBIDDEN`
    - `test_export_csv_returns_streaming_response` — `Content-Disposition` header correct
    - `test_reports_no_data_returns_zeros` — empty filters, all zeros
    - `test_reports_filter_by_category` — breakdown contains only matching category
    - `test_unauthenticated_returns_401`
    - _Requirements: 15.1–15.4, 10.1–10.5_

  - [ ] 12.9 Implement `tests/test_schemas.py` — Hypothesis property-based schema tests
    - Write Hypothesis `@given` test for `ExpenseCreate` round-trip serialization (Property 17)
    - Write Hypothesis `@given` test for `BudgetCreate` and `BudgetResponse` round-trip (Property 17)
    - Write Hypothesis `@given` test for `CategoryCreate` and `CategoryResponse` round-trip (Property 17)
    - Write Hypothesis `@given` test for `ApprovalResponse` round-trip (Property 17)
    - Write Hypothesis `@given` test for `TokenResponse` round-trip (Property 17)
    - Each test annotated: `"""Feature: spendwise-backend, Property 17: Pydantic schema round-trip serialization."""`
    - Use `@settings(max_examples=100)` on all Hypothesis tests
    - _Requirements: 15.7_

  - [ ]* 12.10 Write property-based test for registration identity round-trip (Property 1)
    - **Property 1: Registration Identity Round-Trip**
    - Hypothesis: for any valid (username, email, password), `GET /auth/me` returns matching profile without `password_hash`
    - **Validates: Requirements 3.1, 3.9**

  - [ ]* 12.11 Write property-based test for duplicate registration rejection (Property 2)
    - **Property 2: Duplicate Registration Rejection**
    - Hypothesis: any duplicate email or username → HTTP 400, `USER_ALREADY_EXISTS`
    - **Validates: Requirements 3.2**

  - [ ]* 12.12 Write property-based test for login history persistence (Property 3)
    - **Property 3: Login History Always Written**
    - Hypothesis: every login attempt (valid or invalid) persists a `login_history` row
    - **Validates: Requirements 3.4**

  - [ ]* 12.13 Write property-based test for token refresh round-trip (Property 4)
    - **Property 4: Token Refresh Round-Trip**
    - Hypothesis: login → refresh → `GET /auth/me` succeeds end-to-end
    - **Validates: Requirements 3.6, 3.3**

  - [ ]* 12.14 Write property-based test for role isolation (Property 5)
    - **Property 5: Role Isolation — Users Cannot Access Others' Data**
    - Hypothesis: user A cannot retrieve/modify/delete user B's expenses, categories, budgets
    - **Validates: Requirements 4.2, 4.5**

  - [ ]* 12.15 Write property-based test for unauthenticated access rejection (Property 6)
    - **Property 6: Unauthenticated Access Rejected on All Protected Endpoints**
    - Hypothesis: any protected endpoint without valid JWT → HTTP 401, `UNAUTHORIZED`
    - **Validates: Requirements 4.6**

  - [ ]* 12.16 Write property-based test for forbidden role access (Property 7)
    - **Property 7: Forbidden Role Access Rejected on Elevated Endpoints**
    - Hypothesis: USER role on approvals/reports endpoints → HTTP 403, `FORBIDDEN`
    - **Validates: Requirements 4.5, 7.6, 10.4**

  - [ ]* 12.17 Write property-based test for category active-only visibility (Property 8)
    - **Property 8: Category Active-Only Visibility**
    - Hypothesis: `GET /categories` never includes soft-deleted categories regardless of deletion order
    - **Validates: Requirements 5.2, 5.6**

  - [ ]* 12.18 Write property-based test for expense approval trigger (Property 9)
    - **Property 9: Expense Approval Trigger**
    - Hypothesis: `amount > 5000` → `status=PENDING_APPROVAL` + approval record; `amount ≤ 5000` → `status=COMPLETED` + no approval record
    - **Validates: Requirements 6.1, 7.1, 7.7**

  - [ ]* 12.19 Write property-based test for expense filter correctness (Property 10)
    - **Property 10: Expense Filter Correctness**
    - Hypothesis: every item in `GET /expenses` response satisfies all active filter predicates simultaneously
    - **Validates: Requirements 6.2**

  - [ ]* 12.20 Write property-based test for budget math invariant (Property 11)
    - **Property 11: Budget Math Invariant**
    - Hypothesis: after creation, limit update, or expense post — `remaining_amount = monthly_limit − spent_amount` always holds
    - **Validates: Requirements 8.2, 8.3, 8.6**

  - [ ]* 12.21 Write property-based test for budget exceeded blocks persistence (Property 12)
    - **Property 12: Budget Exceeded Blocks Expense Persistence**
    - Hypothesis: `spent + new_amount > limit` → HTTP 400, `BUDGET_EXCEEDED`, expense count unchanged
    - **Validates: Requirements 8.5**

  - [ ]* 12.22 Write property-based test for recurring next-run date computation (Property 13)
    - **Property 13: Recurring Next-Run Date Computation**
    - Hypothesis: for any `(expense_date, frequency)`, `next_run_date` equals `+7 days` (WEEKLY) or `+1 month` (MONTHLY) from `expense_date`
    - **Validates: Requirements 9.1, 9.3**

  - [ ]* 12.23 Write property-based test for report totals consistency (Property 14)
    - **Property 14: Report Totals Are Internally Consistent**
    - Hypothesis: sum of breakdown `amount` values equals top-level `total_amount`; sum of `count` values equals `total_count`
    - **Validates: Requirements 10.1**

  - [ ]* 12.24 Write property-based test for error response schema invariant (Property 15)
    - **Property 15: Error Response Schema Invariant**
    - Hypothesis: every error response body conforms to `{success: false, message: <str>, error_code: <str>}` with no internal details
    - **Validates: Requirements 11.2, 11.3, 11.4, 11.5**

  - [ ]* 12.25 Write property-based test for request ID on every response (Property 16)
    - **Property 16: Request ID Present on Every Response**
    - Hypothesis: every HTTP response includes `X-Request-ID` header containing a valid UUID v4 string
    - **Validates: Requirements 12.6, 13.3**

- [ ] 13. Checkpoint — Full Test Suite
  - Run `pytest --cov=app --cov-report=term-missing --cov-fail-under=90`
  - Confirm all unit tests pass
  - Confirm coverage is ≥ 90% across all `app/` modules
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 14. Phase 14 — API Documentation Verification
  - [ ] 14.1 Audit all routers for complete OpenAPI metadata
    - For every route in all 7 routers, verify: `summary` is present, `description` is present, `response_model` is set, all applicable `responses` status codes are declared (e.g., 200, 201, 400, 401, 403, 404, 422)
    - Add `openapi_extra={"responses": {...}}` entries for error responses where not already declared
    - _Requirements: 14.1_

  - [ ] 14.2 Audit all Pydantic schemas for `json_schema_extra` examples
    - Verify every request schema (Create, Update, Action, Filter variants) has `json_schema_extra` with a realistic example payload
    - Verify every response schema has `json_schema_extra` with a realistic example
    - _Requirements: 14.4_

  - [ ] 14.3 Verify `/docs` and `/openapi.json` are accessible and correct
    - Start the server locally and confirm `GET /docs` returns 200 and Swagger UI renders
    - Confirm `GET /openapi.json` returns valid OpenAPI 3.x JSON
    - Confirm all 7 tag groups (Auth, Users, Categories, Expenses, Budgets, Approvals, Reports) appear in the UI
    - _Requirements: 14.2, 14.3_

- [ ] 15. Phase 15 — Final Review
  - [ ] 15.1 Architecture compliance audit
    - Search all `app/services/` files: confirm no direct `select()`, `add()`, or `session` calls (no SQL in services)
    - Search all `app/api/` routers: confirm no business logic, calculations, or exception-raising beyond `Depends()`
    - Search all `app/repositories/` files: confirm no `if`/`raise` business logic, no totals calculations
    - Confirm every `def` and `async def` in `app/` has a type annotation on all parameters and return type
    - Confirm every class in `app/` has a docstring
    - _Requirements: 1.1, 2.8_

  - [ ] 15.2 Security audit
    - Search entire codebase for hardcoded secrets, connection strings, or credentials — none permitted
    - Confirm `password_hash` field is absent from all response schemas
    - Confirm no Python traceback, SQL error string, or ORM exception message can reach an HTTP response body
    - Confirm all JWT operations use `settings.SECRET_KEY` exclusively
    - _Requirements: 1.2, 3.10, 11.4_

  - [ ] 15.3 Run full final test suite and confirm 90%+ coverage
    - Run `pytest --cov=app --cov-report=html --cov-fail-under=90`
    - Resolve any remaining failures or coverage gaps
    - _Requirements: 15.2_

---

## Notes

- Tasks marked with `*` are optional property-based tests (Hypothesis). Skip them for a faster MVP build; include them for production-grade correctness guarantees.
- Each task references specific requirement IDs for full traceability.
- Phases are strictly sequential — do not begin Phase N+1 until all non-optional tasks of Phase N are complete.
- Architecture constraints enforced throughout: `async def` everywhere, services never call ORM directly, repositories contain zero business logic, routers contain zero business logic, all exceptions use the custom hierarchy, every function is type-annotated, every class has a docstring.
- Properties 1–17 are documented in `design.md` (Correctness Properties section). Each property-based test task references the design property number and the requirements clause it validates.

## Task Dependency Graph

```json
{
  "waves": [
    {
      "id": 0,
      "tasks": ["1.1", "1.2", "1.3"]
    },
    {
      "id": 1,
      "tasks": ["1.4", "1.5"]
    },
    {
      "id": 2,
      "tasks": ["1.6", "1.7"]
    },
    {
      "id": 3,
      "tasks": ["1.8", "2.1"]
    },
    {
      "id": 4,
      "tasks": ["2.2", "2.9", "2.10"]
    },
    {
      "id": 5,
      "tasks": ["2.3", "2.4"]
    },
    {
      "id": 6,
      "tasks": ["2.5", "2.6", "2.7"]
    },
    {
      "id": 7,
      "tasks": ["2.8"]
    },
    {
      "id": 8,
      "tasks": ["2.11"]
    },
    {
      "id": 9,
      "tasks": ["3.1", "3.2"]
    },
    {
      "id": 10,
      "tasks": ["3.3"]
    },
    {
      "id": 11,
      "tasks": ["3.4", "3.5"]
    },
    {
      "id": 12,
      "tasks": ["3.6"]
    },
    {
      "id": 13,
      "tasks": ["4.1"]
    },
    {
      "id": 14,
      "tasks": ["4.2"]
    },
    {
      "id": 15,
      "tasks": ["4.3"]
    },
    {
      "id": 16,
      "tasks": ["5.1", "6.1", "6.2"]
    },
    {
      "id": 17,
      "tasks": ["5.2"]
    },
    {
      "id": 18,
      "tasks": ["5.3"]
    },
    {
      "id": 19,
      "tasks": ["5.4", "6.3"]
    },
    {
      "id": 20,
      "tasks": ["6.4"]
    },
    {
      "id": 21,
      "tasks": ["7.1", "8.1", "9.1"]
    },
    {
      "id": 22,
      "tasks": ["7.2", "8.2", "9.2"]
    },
    {
      "id": 23,
      "tasks": ["6.5", "7.3", "8.3"]
    },
    {
      "id": 24,
      "tasks": ["9.3"]
    },
    {
      "id": 25,
      "tasks": ["6.6", "7.4", "8.4", "9.4"]
    },
    {
      "id": 26,
      "tasks": ["9.5"]
    },
    {
      "id": 27,
      "tasks": ["10.1", "10.2"]
    },
    {
      "id": 28,
      "tasks": ["10.3"]
    },
    {
      "id": 29,
      "tasks": ["12.1"]
    },
    {
      "id": 30,
      "tasks": ["12.2", "12.3", "12.4"]
    },
    {
      "id": 31,
      "tasks": ["12.5", "12.6", "12.7"]
    },
    {
      "id": 32,
      "tasks": ["12.8", "12.9"]
    },
    {
      "id": 33,
      "tasks": ["12.10", "12.11", "12.12", "12.13", "12.14", "12.15"]
    },
    {
      "id": 34,
      "tasks": ["12.16", "12.17", "12.18", "12.19", "12.20", "12.21"]
    },
    {
      "id": 35,
      "tasks": ["12.22", "12.23", "12.24", "12.25"]
    },
    {
      "id": 36,
      "tasks": ["14.1", "14.2"]
    },
    {
      "id": 37,
      "tasks": ["14.3"]
    },
    {
      "id": 38,
      "tasks": ["15.1", "15.2"]
    },
    {
      "id": 39,
      "tasks": ["15.3"]
    }
  ]
}
```
