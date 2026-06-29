# Design Document — SpendWise Backend

## Overview

SpendWise is a production-grade family/team expense management backend built with FastAPI and PostgreSQL. It exposes a fully documented RESTful JSON API that any frontend (React, Angular, Flutter, mobile) can consume. The system handles five core domains: authentication & identity, expense tracking, per-category monthly budgets, approval workflows for high-value expenses, and aggregated analytics with CSV export.

The fundamental design principle is **strict layer isolation**:

- **Router layer** — HTTP concerns only: parse input, inject dependencies, return response
- **Service layer** — all business rules, calculations, orchestration
- **Repository layer** — all ORM queries; zero business logic
- **Database layer** — PostgreSQL via SQLAlchemy 2.0 Async (asyncpg driver)

Every function is `async def`, every database operation uses `AsyncSession`, and every public interface is fully type-annotated with Pydantic V2 schemas.

---

## Architecture

### Layered Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                        CLIENT (HTTP)                         │
└────────────────────────────┬─────────────────────────────────┘
                             │ HTTP Request
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                        MIDDLEWARE                            │
│  RequestLoggingMiddleware  │  ExceptionMiddleware            │
│  - Assign request_id UUID  │  - Catch unhandled exceptions   │
│  - Log method/path/start   │  - Return safe HTTP 500 body    │
│  - Log status/duration     │  - Log full traceback           │
│  - Attach X-Request-ID     │                                 │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      ROUTER LAYER                            │
│  app/api/{auth,users,expenses,categories,budgets,            │
│           reports,approvals}/router.py                       │
│  - FastAPI APIRouter with tags, summary, description         │
│  - Pydantic V2 schema validation (request body / query)      │
│  - Dependency injection: get_db, get_current_user,           │
│    require_manager, require_admin                            │
│  - Delegates 100% of logic to service layer                  │
└────────────────────────────┬─────────────────────────────────┘
                             │ calls service
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      SERVICE LAYER                           │
│  app/services/{auth,user,expense,category,budget,            │
│                approval,report}_service.py                   │
│  - All business logic and orchestration                      │
│  - Expense approval rule (amount > 5000)                     │
│  - Budget enforcement (BudgetExceededException)              │
│  - Recurring expense scheduling                              │
│  - Analytics aggregation                                     │
│  - No SQL, no ORM calls — delegates to repositories          │
└────────────────────────────┬─────────────────────────────────┘
                             │ calls repository
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                    REPOSITORY LAYER                          │
│  app/repositories/{user,expense,category,budget,             │
│                    approval,report}_repository.py            │
│  - All SQLAlchemy 2.0 ORM queries                            │
│  - CRUD operations via AsyncSession                          │
│  - Filtering, pagination, sorting                            │
│  - No business logic, no calculations                        │
└────────────────────────────┬─────────────────────────────────┘
                             │ AsyncSession
                             ▼
┌──────────────────────────────────────────────────────────────┐
│                      DATABASE LAYER                          │
│  PostgreSQL (production) / SQLite in-memory (tests)          │
│  Alembic migrations — all schema changes via migration files │
└──────────────────────────────────────────────────────────────┘
```

### Key Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Framework | FastAPI | Async-native, automatic OpenAPI generation, Pydantic integration |
| ORM | SQLAlchemy 2.0 Async | Production-grade async ORM, full type support |
| Driver | asyncpg | Fastest async PostgreSQL driver |
| Auth | JWT (access + refresh) | Stateless, scalable, standard |
| Passwords | bcrypt via Passlib | Industry standard, salted hashes |
| Validation | Pydantic V2 | Strict typing, JSON schema generation for Swagger |
| Migrations | Alembic | SQLAlchemy-native, version-controlled schema |
| Logging | Loguru | Structured, rotation-capable, minimal setup |
| Config | pydantic-settings | Type-safe, env-file aware configuration |

---

## Components and Interfaces

### Project Folder Structure

```
spendwise/
├── app/
│   ├── api/
│   │   ├── auth/
│   │   │   ├── router.py       # POST /auth/register, /login, /refresh, /logout; GET /auth/me
│   │   │   └── schemas.py      # RegisterRequest, LoginRequest, TokenResponse, UserProfile
│   │   ├── users/
│   │   │   ├── router.py       # Admin: GET /users, GET/PUT/DELETE /users/{id}
│   │   │   └── schemas.py      # UserResponse, UserUpdateRequest
│   │   ├── expenses/
│   │   │   ├── router.py       # GET/POST /expenses, GET/PUT/DELETE /expenses/{id}
│   │   │   └── schemas.py      # ExpenseCreate, ExpenseUpdate, ExpenseResponse
│   │   ├── categories/
│   │   │   ├── router.py       # GET/POST /categories, GET/PUT/DELETE /categories/{id}
│   │   │   └── schemas.py      # CategoryCreate, CategoryUpdate, CategoryResponse
│   │   ├── budgets/
│   │   │   ├── router.py       # GET/POST /budgets, GET/PUT /budgets/{id}
│   │   │   └── schemas.py      # BudgetCreate, BudgetUpdate, BudgetResponse
│   │   ├── reports/
│   │   │   ├── router.py       # GET /reports, GET /reports/export
│   │   │   └── schemas.py      # ReportFilters, ReportResponse, BreakdownItem
│   │   └── approvals/
│   │       ├── router.py       # GET /approvals, PUT /approvals/{id}
│   │       └── schemas.py      # ApprovalResponse, ApprovalActionRequest
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── user_service.py
│   │   ├── expense_service.py
│   │   ├── category_service.py
│   │   ├── budget_service.py
│   │   ├── approval_service.py
│   │   └── report_service.py
│   ├── repositories/
│   │   ├── user_repository.py
│   │   ├── expense_repository.py
│   │   ├── category_repository.py
│   │   ├── budget_repository.py
│   │   ├── approval_repository.py
│   │   └── report_repository.py
│   ├── schemas/
│   │   ├── common.py           # SuccessResponse, ErrorResponse, PaginatedResponse
│   │   └── pagination.py       # PaginationParams
│   ├── models/
│   │   ├── base.py             # DeclarativeBase, common columns mixin
│   │   ├── user.py
│   │   ├── login_history.py
│   │   ├── category.py
│   │   ├── expense.py
│   │   ├── budget.py
│   │   ├── recurring_expense.py
│   │   └── approval.py
│   ├── database/
│   │   ├── engine.py           # create_async_engine, AsyncSessionLocal
│   │   └── session.py          # get_db dependency (async generator)
│   ├── core/
│   │   ├── config.py           # pydantic-settings Settings class
│   │   └── security.py         # JWT creation/verification, password hashing
│   ├── dependencies/
│   │   └── auth.py             # get_current_user, require_manager, require_admin
│   ├── exceptions/
│   │   └── exceptions.py       # BaseAppException and all subclasses
│   └── utils/
│       ├── csv_utils.py        # CSV generation helpers
│       ├── date_utils.py       # next_run_date computation
│       └── pagination.py       # offset/limit helpers
├── middleware/
│   ├── logging_middleware.py   # RequestLoggingMiddleware
│   └── exception_middleware.py # ExceptionMiddleware
├── tests/
│   ├── conftest.py             # fixtures: async client, test DB, seeded users
│   ├── test_auth.py
│   ├── test_users.py
│   ├── test_expenses.py
│   ├── test_categories.py
│   ├── test_budgets.py
│   ├── test_approvals.py
│   ├── test_reports.py
│   └── test_schemas.py         # round-trip serialization property tests
├── logs/
│   └── application.log
├── alembic/
│   ├── env.py
│   └── versions/
├── main.py
├── alembic.ini
├── requirements.txt
└── .env
```


### API Endpoint Inventory

#### Auth (`/auth`) — tag: `Auth`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| POST | `/auth/register` | No | — | Register new user, returns public profile |
| POST | `/auth/login` | No | — | Authenticate, returns access + refresh tokens |
| POST | `/auth/refresh` | No | — | Exchange refresh token for new access token |
| POST | `/auth/logout` | Bearer | ANY | Invalidate session |
| GET | `/auth/me` | Bearer | ANY | Return authenticated user's profile |

#### Categories (`/categories`) — tag: `Categories`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| POST | `/categories` | Bearer | ANY | Create category for current user |
| GET | `/categories` | Bearer | ANY | List active categories for current user |
| GET | `/categories/{id}` | Bearer | ANY | Get single category (owner only) |
| PUT | `/categories/{id}` | Bearer | ANY | Update category (owner only) |
| DELETE | `/categories/{id}` | Bearer | ANY | Soft-delete category (owner only) |

#### Expenses (`/expenses`) — tag: `Expenses`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| POST | `/expenses` | Bearer | ANY | Create expense; triggers budget check + approval rule |
| GET | `/expenses` | Bearer | ANY/MANAGER/ADMIN | Paginated list; MANAGER/ADMIN see all users |
| GET | `/expenses/{id}` | Bearer | ANY/MANAGER/ADMIN | Get single expense |
| PUT | `/expenses/{id}` | Bearer | OWNER | Update expense; re-runs budget + approval rule |
| DELETE | `/expenses/{id}` | Bearer | OWNER/ADMIN | Hard-delete expense |

Query params for `GET /expenses`: `category_id`, `start_date`, `end_date`, `status`, `tag`, `page`, `page_size`, `sort_by` (`expense_date`\|`amount`), `sort_order` (`asc`\|`desc`)

#### Budgets (`/budgets`) — tag: `Budgets`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| POST | `/budgets` | Bearer | ANY | Create budget for category/month/year |
| GET | `/budgets` | Bearer | ANY | List all budgets for current user |
| GET | `/budgets/{id}` | Bearer | ANY | Get single budget |
| PUT | `/budgets/{id}` | Bearer | OWNER | Update monthly_limit; recalculate remaining |

#### Approvals (`/approvals`) — tag: `Approvals`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| GET | `/approvals` | Bearer | MANAGER/ADMIN | List all PENDING approvals |
| PUT | `/approvals/{id}` | Bearer | MANAGER/ADMIN | Approve or reject an expense |

#### Reports (`/reports`) — tag: `Reports`

| Method | Path | Auth | Role | Description |
|--------|------|------|------|-------------|
| GET | `/reports` | Bearer | MANAGER/ADMIN | Analytics summary with filters |
| GET | `/reports/export` | Bearer | MANAGER/ADMIN | StreamingResponse CSV download |

Query params for reports: `username`, `category_id`, `start_date`, `end_date`

---

### Core Service Interfaces

```python
# app/services/expense_service.py (abbreviated signatures)
class ExpenseService:
    async def create_expense(
        self,
        db: AsyncSession,
        user: User,
        data: ExpenseCreate
    ) -> Expense: ...

    async def update_expense(
        self,
        db: AsyncSession,
        user: User,
        expense_id: UUID,
        data: ExpenseUpdate
    ) -> Expense: ...

# app/services/budget_service.py
class BudgetService:
    async def validate_budget(
        self,
        db: AsyncSession,
        user_id: UUID,
        category_id: UUID,
        month: int,
        year: int,
        amount: Decimal
    ) -> None: ...  # raises BudgetExceededException

    async def increment_spent(
        self,
        db: AsyncSession,
        budget: Budget,
        amount: Decimal
    ) -> Budget: ...

# app/services/approval_service.py
class ApprovalService:
    async def process_action(
        self,
        db: AsyncSession,
        approver: User,
        approval_id: UUID,
        action: ApprovalActionRequest
    ) -> Approval: ...

# app/services/report_service.py
class ReportService:
    async def get_analytics(
        self,
        db: AsyncSession,
        filters: ReportFilters
    ) -> ReportResponse: ...

    async def export_csv(
        self,
        db: AsyncSession,
        filters: ReportFilters
    ) -> StreamingResponse: ...
```

### FastAPI Dependency Chain

```python
# Dependency resolution for a protected endpoint
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Decode JWT, load user from DB, verify is_active."""
    ...

async def require_manager(
    current_user: User = Depends(get_current_user)
) -> User:
    """Raise HTTP 403 if role not in {MANAGER, ADMIN}."""
    ...

async def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Raise HTTP 403 if role is not ADMIN."""
    ...
```

---

## Data Models

### SQLAlchemy ORM Models

#### Base Mixin

```python
# app/models/base.py
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped
from sqlalchemy import DateTime, func
import uuid
from datetime import datetime

class Base(DeclarativeBase):
    pass

class TimestampMixin:
    """Adds created_at and updated_at to any model."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
        onupdate=func.now(), nullable=False
    )
```

#### User Model

```python
# app/models/user.py
class UserRole(str, enum.Enum):
    USER = "USER"
    MANAGER = "MANAGER"
    ADMIN = "ADMIN"

class User(Base, TimestampMixin):
    """Represents an authenticated system user with role-based access."""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), nullable=False, default=UserRole.USER
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Relationships
    login_history: Mapped[list["LoginHistory"]] = relationship(back_populates="user")
    categories: Mapped[list["Category"]] = relationship(back_populates="user")
    expenses: Mapped[list["Expense"]] = relationship(back_populates="user")
    budgets: Mapped[list["Budget"]] = relationship(back_populates="user")
```

#### LoginHistory Model

```python
# app/models/login_history.py
class LoginStatus(str, enum.Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"

class LoginHistory(Base):
    """Audit trail for every login attempt, success or failure."""
    __tablename__ = "login_history"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    login_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ip_address: Mapped[str | None] = mapped_column(String(45))
    device: Mapped[str | None] = mapped_column(String(255))
    browser: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[LoginStatus] = mapped_column(Enum(LoginStatus), nullable=False)

    user: Mapped["User"] = relationship(back_populates="login_history")
```

#### Category Model

```python
# app/models/category.py
class Category(Base):
    """User-defined expense category for organizing spending."""
    __tablename__ = "categories"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    user: Mapped["User"] = relationship(back_populates="categories")
    expenses: Mapped[list["Expense"]] = relationship(back_populates="category")
    budgets: Mapped[list["Budget"]] = relationship(back_populates="category")
```

#### Expense Model

```python
# app/models/expense.py
class ExpenseStatus(str, enum.Enum):
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"

class Expense(Base, TimestampMixin):
    """Tracks an individual spending event by a user."""
    __tablename__ = "expenses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payment_method: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[ExpenseStatus] = mapped_column(Enum(ExpenseStatus), nullable=False)
    tag: Mapped[str | None] = mapped_column(String(100), index=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    user: Mapped["User"] = relationship(back_populates="expenses")
    category: Mapped["Category"] = relationship(back_populates="expenses")
    approval: Mapped["Approval | None"] = relationship(back_populates="expense", uselist=False)
    recurring_config: Mapped["RecurringExpense | None"] = relationship(
        back_populates="expense", uselist=False
    )
```


#### Budget Model

```python
# app/models/budget.py
class Budget(Base):
    """Monthly spending limit for a user in a specific category."""
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("user_id", "category_id", "month", "year", name="uq_budget_period"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("categories.id"), nullable=False)
    monthly_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)   # 1–12
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    spent_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    remaining_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    user: Mapped["User"] = relationship(back_populates="budgets")
    category: Mapped["Category"] = relationship(back_populates="budgets")
```

#### RecurringExpense Model

```python
# app/models/recurring_expense.py
class RecurringFrequency(str, enum.Enum):
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"

class RecurringExpense(Base):
    """Scheduling configuration for automatically generated recurring expenses."""
    __tablename__ = "recurring_expenses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    expense_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("expenses.id"), unique=True, nullable=False
    )
    frequency: Mapped[RecurringFrequency] = mapped_column(Enum(RecurringFrequency), nullable=False)
    next_run_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_run_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    expense: Mapped["Expense"] = relationship(back_populates="recurring_config")
```

#### Approval Model

```python
# app/models/approval.py
class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class Approval(Base):
    """Approval record for expenses that exceed the 5000 threshold."""
    __tablename__ = "approvals"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    expense_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("expenses.id"), unique=True, nullable=False
    )
    approver_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus), nullable=False, default=ApprovalStatus.PENDING
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    expense: Mapped["Expense"] = relationship(back_populates="approval")
    approver: Mapped["User | None"] = relationship()
```

### Pydantic V2 Schema Examples

```python
# app/api/expenses/schemas.py
class ExpenseCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "title": "Grocery Shopping",
            "amount": 1500.00,
            "expense_date": "2024-01-15",
            "category_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "payment_method": "UPI",
            "tag": "food",
            "is_recurring": False
        }
    })

    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    expense_date: date
    category_id: UUID
    payment_method: str | None = Field(None, max_length=50)
    tag: str | None = Field(None, max_length=100)
    is_recurring: bool = False
    frequency: RecurringFrequency | None = None  # required if is_recurring=True

class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    category_id: UUID
    title: str
    description: str | None
    amount: Decimal
    expense_date: date
    payment_method: str | None
    status: ExpenseStatus
    tag: str | None
    is_recurring: bool
    created_at: datetime
    updated_at: datetime
```

### Entity Relationship Diagram

```
users ──< login_history
users ──< categories
users ──< expenses ──< approvals
users ──< budgets
          categories ──< expenses
          categories ──< budgets
          expenses ──○ recurring_expenses
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

---

### Property 1: Registration Identity Round-Trip

*For any* valid (username, email, password) triple, registering a user and then calling `GET /auth/me` with the resulting token SHALL return a profile whose `username` and `email` match the registration input, and the profile SHALL never contain a `password_hash` field.

**Validates: Requirements 3.1, 3.9**

---

### Property 2: Duplicate Registration Rejection

*For any* user that has already been registered, attempting to register again with the same `email` OR the same `username` SHALL return HTTP 400 with `error_code: "USER_ALREADY_EXISTS"`, regardless of what other fields are provided.

**Validates: Requirements 3.2**

---

### Property 3: Login History Always Written

*For any* login attempt — whether the credentials are valid, invalid, or the account inactive — a `login_history` record SHALL be persisted after the request completes, containing the correct outcome status (SUCCESS or FAILED).

**Validates: Requirements 3.4**

---

### Property 4: Token Refresh Round-Trip

*For any* registered active user, the sequence: login → receive refresh token → call `POST /auth/refresh` → receive new access token → call `GET /auth/me` SHALL succeed end-to-end and return the correct user profile.

**Validates: Requirements 3.6, 3.3**

---

### Property 5: Role Isolation — Users Cannot Access Others' Data

*For any* two distinct authenticated users A and B, user A SHALL NOT be able to retrieve, modify, or delete any expense, category, or budget that belongs to user B. Any such attempt SHALL return HTTP 403 or HTTP 404.

**Validates: Requirements 4.2, 4.5**

---

### Property 6: Unauthenticated Access Rejected on All Protected Endpoints

*For any* protected endpoint in the system, a request made without a valid JWT access token SHALL return HTTP 401 with `error_code: "UNAUTHORIZED"`.

**Validates: Requirements 4.6**

---

### Property 7: Forbidden Role Access Rejected on Elevated Endpoints

*For any* endpoint that requires MANAGER or ADMIN role (approvals, reports), a request authenticated as USER role SHALL return HTTP 403 with `error_code: "FORBIDDEN"`.

**Validates: Requirements 4.5, 7.6, 10.4**

---

### Property 8: Category Active-Only Visibility

*For any* user with a mix of active and soft-deleted categories, `GET /categories` SHALL return only categories where `is_active = true`. No soft-deleted category SHALL appear in the listing, regardless of when it was deleted.

**Validates: Requirements 5.2, 5.6**

---

### Property 9: Expense Approval Trigger

*For any* expense creation or update where `amount > 5000`, the resulting expense record SHALL have `status = PENDING_APPROVAL` AND an `approvals` record with `status = PENDING` SHALL exist for that expense. *For any* expense where `amount ≤ 5000`, the expense SHALL have `status = COMPLETED` AND no `approvals` record SHALL exist for it.

**Validates: Requirements 6.1, 7.1, 7.7**

---

### Property 10: Expense Filter Correctness

*For any* `GET /expenses` request with one or more filters applied (`category_id`, `start_date`, `end_date`, `status`, `tag`), every expense in the paginated response SHALL satisfy all active filter predicates simultaneously. No expense that fails any filter condition SHALL appear in the result.

**Validates: Requirements 6.2**

---

### Property 11: Budget Math Invariant

*For any* budget record at any point in time — whether after creation, after a monthly_limit update, or after an expense is successfully posted against it — the following invariant SHALL hold: `remaining_amount = monthly_limit − spent_amount`.

**Validates: Requirements 8.2, 8.3, 8.6**

---

### Property 12: Budget Exceeded Blocks Expense Persistence

*For any* combination of `(current_spent_amount, monthly_limit, new_expense_amount)` where `current_spent_amount + new_expense_amount > monthly_limit`, submitting the expense SHALL return HTTP 400 with `error_code: "BUDGET_EXCEEDED"` AND the total number of expense records in the database SHALL remain unchanged.

**Validates: Requirements 8.5**

---

### Property 13: Recurring Next-Run Date Computation

*For any* (expense_date, frequency) pair, the computed `next_run_date` stored in `recurring_expenses` SHALL equal: `expense_date + 7 days` when `frequency = WEEKLY`, or `expense_date + 1 calendar month` when `frequency = MONTHLY`. After each occurrence is processed, the new `next_run_date` SHALL be recomputed from the previous `next_run_date` using the same rule.

**Validates: Requirements 9.1, 9.3**

---

### Property 14: Report Totals Are Internally Consistent

*For any* `GET /reports` response, the sum of all `amount` values across all category breakdown items SHALL equal the top-level `total_amount`, and the sum of all `count` values across all category breakdown items SHALL equal the top-level `total_count`.

**Validates: Requirements 10.1**

---

### Property 15: Error Response Schema Invariant

*For any* error condition (custom exception, unhandled exception, validation failure, or authorization failure), the HTTP response body SHALL conform to `{"success": false, "message": <non-empty string>, "error_code": <non-empty string>}` and SHALL NOT contain any SQL error text, Python traceback, ORM exception detail, or internal implementation detail.

**Validates: Requirements 11.2, 11.3, 11.4, 11.5**

---

### Property 16: Request ID Present on Every Response

*For any* HTTP request to any endpoint in the system, the response SHALL include an `X-Request-ID` header whose value is a valid UUID v4 string, and that same request ID SHALL be present in the corresponding log entry.

**Validates: Requirements 12.6, 13.3**

---

### Property 17: Pydantic Schema Round-Trip Serialization

*For any* valid model instance of any Pydantic schema in the system (ExpenseCreate, ExpenseResponse, BudgetResponse, CategoryResponse, ApprovalResponse, TokenResponse, etc.), serializing the instance to a JSON-compatible dictionary and then deserializing it back SHALL produce an object equal to the original, with no field loss, type coercion errors, or validation failures.

**Validates: Requirements 2.8, 15.7**

---

## Error Handling

### Custom Exception Hierarchy

```python
# app/exceptions/exceptions.py

class BaseAppException(Exception):
    """Base for all application-specific exceptions.
    
    All subclasses produce a standardized {success, message, error_code} 
    HTTP response. Internal details are never forwarded to the client.
    """
    def __init__(self, status_code: int, message: str, error_code: str) -> None:
        self.status_code = status_code
        self.message = message
        self.error_code = error_code
        super().__init__(message)

class NotFoundException(BaseAppException):
    """Raised when a requested resource does not exist or is inaccessible."""
    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(404, message, "NOT_FOUND")

class ValidationException(BaseAppException):
    """Raised for business-level validation failures (beyond Pydantic schema)."""
    def __init__(self, message: str) -> None:
        super().__init__(422, message, "VALIDATION_ERROR")

class UnauthorizedException(BaseAppException):
    """Raised when authentication fails or token is invalid/expired."""
    def __init__(self, message: str = "Authentication required.", error_code: str = "UNAUTHORIZED") -> None:
        super().__init__(401, message, error_code)

class ForbiddenException(BaseAppException):
    """Raised when authenticated user lacks permission for the action."""
    def __init__(self, message: str = "Access denied.") -> None:
        super().__init__(403, message, "FORBIDDEN")

class ConflictException(BaseAppException):
    """Raised when a uniqueness constraint is violated (e.g., duplicate user)."""
    def __init__(self, message: str, error_code: str = "CONFLICT") -> None:
        super().__init__(400, message, error_code)

class ApprovalException(BaseAppException):
    """Raised for approval workflow violations."""
    def __init__(self, message: str, error_code: str) -> None:
        super().__init__(400, message, error_code)

class BudgetExceededException(BaseAppException):
    """Raised when an expense would exceed the monthly category budget."""
    def __init__(self, message: str = "Expense exceeds monthly budget limit.") -> None:
        super().__init__(400, message, "BUDGET_EXCEEDED")
```

### Error Response Schema

```python
# app/schemas/common.py
class ErrorResponse(BaseModel):
    """Standardized error response for all failure conditions."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "success": False,
            "message": "Resource not found.",
            "error_code": "NOT_FOUND"
        }
    })
    success: bool = False
    message: str
    error_code: str
```

### Global Exception Handler Registration

```python
# main.py
from fastapi.responses import JSONResponse

@app.exception_handler(BaseAppException)
async def app_exception_handler(request: Request, exc: BaseAppException) -> JSONResponse:
    """Convert any BaseAppException subclass to a safe JSON error response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": exc.message, "error_code": exc.error_code}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle Pydantic V2 validation errors with a consistent error shape."""
    return JSONResponse(
        status_code=422,
        content={"success": False, "message": str(exc.errors()), "error_code": "VALIDATION_ERROR"}
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch all unhandled exceptions; log full traceback, return safe 500."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Internal server error.", "error_code": "INTERNAL_ERROR"}
    )
```

### Error Handling Decision Table

| Trigger | Exception Class | HTTP Code | `error_code` |
|---|---|---|---|
| Resource not found / no access | `NotFoundException` | 404 | `NOT_FOUND` |
| Business validation failure | `ValidationException` | 422 | `VALIDATION_ERROR` |
| Missing / expired JWT | `UnauthorizedException` | 401 | `UNAUTHORIZED` |
| Wrong credentials / inactive user | `UnauthorizedException` | 401 | `INVALID_CREDENTIALS` |
| Invalid / expired refresh token | `UnauthorizedException` | 401 | `INVALID_TOKEN` |
| Insufficient role | `ForbiddenException` | 403 | `FORBIDDEN` |
| Duplicate username or email | `ConflictException` | 400 | `USER_ALREADY_EXISTS` |
| Budget limit exceeded | `BudgetExceededException` | 400 | `BUDGET_EXCEEDED` |
| Rejection without reason | `ApprovalException` | 400 | `REJECTION_REASON_REQUIRED` |
| Pydantic schema validation | `RequestValidationError` | 422 | `VALIDATION_ERROR` |
| Any unhandled exception | `Exception` (global) | 500 | `INTERNAL_ERROR` |

---

## Testing Strategy

### Framework and Tooling

| Tool | Purpose |
|---|---|
| `pytest` + `pytest-asyncio` | Async test runner |
| `httpx.AsyncClient` | In-process async HTTP client for FastAPI |
| `hypothesis` | Property-based testing library (Python) |
| `pytest-cov` | Coverage measurement targeting 90%+ |
| SQLite in-memory or test PostgreSQL | Test database isolation via dependency override |

### Test Database Isolation

```python
# tests/conftest.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.database.session import get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest.fixture
async def db_session(engine):
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

# Seeded role fixtures
@pytest.fixture
async def user_token(client): ...   # registers + logs in as USER
@pytest.fixture
async def manager_token(client): ...  # registers + logs in as MANAGER
@pytest.fixture
async def admin_token(client): ...    # registers + logs in as ADMIN
```

### Test Coverage Requirements

For every API endpoint, four test cases minimum:

| Test Type | Scenario | Expected Outcome |
|---|---|---|
| **Positive** | Valid input, correct role | HTTP 200/201 with correct response schema |
| **Negative** | Invalid input / missing fields | HTTP 400 or 422 with `error_code` |
| **Unauthorized** | No token or invalid token | HTTP 401 `UNAUTHORIZED` |
| **Forbidden Role** | Wrong role for endpoint | HTTP 403 `FORBIDDEN` |

### Property-Based Tests (Hypothesis)

Each property from the Correctness Properties section is implemented as a Hypothesis test with `@settings(max_examples=100)`. Tag format: `Feature: spendwise-backend, Property N: <property_text>`

```python
# tests/test_schemas.py — Property 17: Pydantic schema round-trip
from hypothesis import given, settings
from hypothesis import strategies as st
from app.api.expenses.schemas import ExpenseCreate
import json

@given(
    title=st.text(min_size=1, max_size=255),
    amount=st.decimals(min_value="0.01", max_value="99999.99", places=2),
    expense_date=st.dates(),
    tag=st.one_of(st.none(), st.text(max_size=100)),
)
@settings(max_examples=100)
def test_expense_create_schema_round_trip(title, amount, expense_date, tag):
    """Feature: spendwise-backend, Property 17: Pydantic schema round-trip serialization."""
    data = ExpenseCreate(
        title=title,
        amount=amount,
        expense_date=expense_date,
        category_id=uuid.uuid4(),
        tag=tag,
        is_recurring=False,
    )
    serialized = data.model_dump(mode="json")
    deserialized = ExpenseCreate.model_validate(serialized)
    assert deserialized == data
```

```python
# tests/test_budgets.py — Property 12: Budget exceeded blocks persistence
@given(
    monthly_limit=st.decimals(min_value="100", max_value="10000", places=2),
    spent_amount=st.decimals(min_value="0", max_value="9999", places=2),
    excess=st.decimals(min_value="0.01", max_value="1000", places=2),
)
@settings(max_examples=100)
async def test_budget_exceeded_blocks_expense(client, monthly_limit, spent_amount, excess):
    """Feature: spendwise-backend, Property 12: Budget exceeded blocks expense persistence."""
    # Setup: create budget with spent_amount already at monthly_limit - excess + delta
    # Attempt: create expense with amount = excess + delta such that total > limit
    # Assert: HTTP 400, error_code BUDGET_EXCEEDED, expense count unchanged
    ...
```

```python
# tests/test_expenses.py — Property 9: Approval trigger
@given(amount=st.decimals(min_value="5000.01", max_value="100000", places=2))
@settings(max_examples=100)
async def test_approval_triggered_for_high_amount(client, user_token, amount):
    """Feature: spendwise-backend, Property 9: Expense approval trigger (amount > 5000)."""
    ...  # create expense, assert status=PENDING_APPROVAL, approval record exists

@given(amount=st.decimals(min_value="0.01", max_value="5000", places=2))
@settings(max_examples=100)
async def test_no_approval_for_low_amount(client, user_token, amount):
    """Feature: spendwise-backend, Property 9: Expense approval trigger (amount ≤ 5000)."""
    ...  # create expense, assert status=COMPLETED, no approval record
```

### Unit Test Examples

```python
# tests/test_auth.py
async def test_register_success(client):                    # Positive
async def test_register_duplicate_email_returns_400(client): # Negative (Property 2)
async def test_register_duplicate_username_returns_400(client): # Negative (Property 2)
async def test_login_success_returns_tokens(client):        # Positive
async def test_login_invalid_password_returns_401(client):  # Negative
async def test_login_always_writes_login_history(client):   # Property 3
async def test_refresh_valid_token(client):                 # Property 4
async def test_refresh_invalid_token_returns_401(client):   # Negative
async def test_logout_success(client):                      # Positive
async def test_get_me_with_valid_token(client):             # Positive (Property 1)
async def test_get_me_no_token_returns_401(client):         # Unauthorized (Property 6)

# tests/test_expenses.py
async def test_create_expense_success(client):
async def test_create_expense_invalid_amount_returns_422(client):
async def test_create_expense_no_token_returns_401(client):
async def test_create_expense_amount_exceeds_5000_pending_approval(client):  # Property 9
async def test_get_expenses_filter_by_category(client):    # Property 10
async def test_get_expenses_user_sees_only_own(client):    # Property 5
async def test_get_expenses_manager_sees_all(client):      # Req 6.3
async def test_delete_expense_success(client):
async def test_delete_expense_other_user_returns_403(client):

# tests/test_budgets.py
async def test_create_budget_success(client):
async def test_budget_exceeded_returns_400(client):         # Property 12
async def test_budget_math_invariant(client):               # Property 11
async def test_update_budget_recalculates_remaining(client): # Property 11

# tests/test_approvals.py
async def test_approve_expense_success(client):
async def test_reject_expense_with_reason(client):
async def test_reject_without_reason_returns_400(client):   # Property 15 edge case
async def test_user_cannot_approve_returns_403(client):     # Property 7
async def test_pending_approvals_only_returned(client):     # Property (req 7.2)

# tests/test_reports.py
async def test_get_reports_manager_success(client):
async def test_get_reports_user_returns_403(client):        # Property 7
async def test_export_csv_returns_streaming_response(client):
async def test_reports_no_data_returns_zeros(client):       # Req 10.5

# tests/test_schemas.py — round-trip property tests for all schemas
# Property 17: ExpenseCreate, ExpenseResponse, BudgetCreate, BudgetResponse,
#              CategoryCreate, CategoryResponse, ApprovalResponse, TokenResponse
```

### Coverage Strategy

```
pytest --cov=app --cov-report=term-missing --cov-fail-under=90
```

All modules in `app/` are measured. The following areas are targeted for 100% coverage:
- Exception hierarchy (all branches)
- Budget enforcement logic
- Approval trigger logic
- Recurring expense date computation
- JWT creation and verification paths

---

## Security Design

### JWT Token Strategy

```python
# app/core/security.py
from jose import jwt, JWTError
from passlib.context import CryptContext
from datetime import datetime, timedelta, timezone

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain, hashed)

def create_access_token(subject: str, role: str, settings: Settings) -> str:
    """Create a short-lived JWT access token signed with SECRET_KEY."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": subject, "role": role, "type": "access", "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

def create_refresh_token(subject: str, settings: Settings) -> str:
    """Create a long-lived JWT refresh token signed with SECRET_KEY."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": subject, "type": "refresh", "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")

def decode_token(token: str, settings: Settings) -> dict:
    """Decode and verify a JWT token, raising UnauthorizedException on failure."""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except JWTError:
        raise UnauthorizedException(error_code="INVALID_TOKEN")
```

### Security Configuration

```python
# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    APP_NAME: str = "SpendWise"
    DEBUG: bool = False

settings = Settings()
```

### OAuth2 Dependency

```python
# app/dependencies/auth.py
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode JWT, load user, verify is_active. Raises 401 on any failure."""
    payload = decode_token(token, settings)
    user_id = payload.get("sub")
    user = await user_repository.get_by_id(db, UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedException(error_code="UNAUTHORIZED")
    return user
```

### Security Rules Summary

- Passwords are **never** stored in plaintext; only bcrypt hashes stored in `password_hash`
- JWT tokens are signed with `SECRET_KEY`; algorithm is HS256
- Access tokens expire per `ACCESS_TOKEN_EXPIRE_MINUTES` (default 30 min)
- Refresh tokens expire per `REFRESH_TOKEN_EXPIRE_DAYS` (default 7 days)
- `password_hash` is **never** included in any response schema
- No stack traces, SQL errors, or internal exception details ever reach the client
- Role checks enforce the principle of least privilege via dependency injection

---

## Middleware Design

### RequestLoggingMiddleware

```python
# middleware/logging_middleware.py
import uuid
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Attaches a unique request_id to every request; logs method, path, 
    status code, and duration. Adds X-Request-ID to every response."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()
        request.state.request_id = request_id

        logger.bind(request_id=request_id).info(
            f"→ {request.method} {request.url.path}"
        )

        response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.bind(request_id=request_id).info(
            f"← {response.status_code} {request.method} {request.url.path} "
            f"[{duration_ms:.1f}ms]"
        )

        response.headers["X-Request-ID"] = request_id
        return response
```

### ExceptionMiddleware

```python
# middleware/exception_middleware.py
class ExceptionMiddleware(BaseHTTPMiddleware):
    """Catches any exception that escapes route handlers. Logs full traceback
    internally. Returns a safe HTTP 500 response to the client."""

    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.bind(request_id=request_id).error(
                f"Unhandled exception: {exc}", exc_info=True
            )
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "message": "Internal server error.",
                    "error_code": "INTERNAL_ERROR",
                },
            )
```

### Middleware Registration Order in `main.py`

```python
# main.py — middleware and router mounting order
app = FastAPI(title="SpendWise API", version="1.0.0")

# 1. Exception middleware — outermost, catches everything
app.add_middleware(ExceptionMiddleware)

# 2. Request logging middleware — inner, attaches request_id and logs
app.add_middleware(RequestLoggingMiddleware)

# 3. Routers — mounted after middleware
app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(categories_router, prefix="/categories", tags=["Categories"])
app.include_router(expenses_router, prefix="/expenses", tags=["Expenses"])
app.include_router(budgets_router, prefix="/budgets", tags=["Budgets"])
app.include_router(approvals_router, prefix="/approvals", tags=["Approvals"])
app.include_router(reports_router, prefix="/reports", tags=["Reports"])
app.include_router(users_router, prefix="/users", tags=["Users"])
```

### Logging Configuration

```python
# app/core/config.py (logging setup, called from main.py)
from loguru import logger

def configure_logging() -> None:
    """Configure Loguru to write structured logs to file and stdout."""
    logger.remove()  # Remove default handler
    logger.add(
        "logs/application.log",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {extra[request_id]} | {message}",
        enqueue=True,      # Thread-safe async logging
    )
    logger.add(
        sys.stdout,
        level="INFO",
        format="{time:HH:mm:ss} | {level} | {message}",
        colorize=True,
    )
```

---

