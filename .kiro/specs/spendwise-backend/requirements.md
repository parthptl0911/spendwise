# Requirements Document

## Introduction

SpendWise is a production-grade family expense management backend built with FastAPI, PostgreSQL, SQLAlchemy 2.0 Async, Pydantic V2, JWT authentication, Alembic migrations, and Pytest. The system enables families and teams to track expenses, monitor per-category monthly budgets, enforce approval workflows for large expenses, generate analytics reports, and export data as CSV. It exposes a RESTful JSON API designed to integrate with any frontend (React, Angular, Flutter, mobile apps) and is fully documented via Swagger/OpenAPI.

The architecture strictly follows a layered pattern: Router → Service → Repository → Database. Routers handle request validation and dependency injection only. Services contain all business logic. Repositories contain all ORM queries. Every layer uses async/await and AsyncSession exclusively.

---

## Glossary

- **System**: The SpendWise backend application as a whole.
- **Auth_Module**: The authentication subsystem responsible for registration, login, token management, and session tracking.
- **Expense_Service**: The service layer component responsible for expense business rules, budget validation, and approval triggering.
- **Budget_Service**: The service layer component responsible for budget enforcement and monthly spending calculations.
- **Approval_Service**: The service layer component responsible for managing expense approval and rejection workflows.
- **Report_Service**: The service layer component responsible for analytics aggregation and CSV export.
- **User_Repository**: The repository layer component for all user-related database operations.
- **Expense_Repository**: The repository layer component for all expense-related database operations.
- **Category_Repository**: The repository layer component for all category-related database operations.
- **Budget_Repository**: The repository layer component for all budget-related database operations.
- **Approval_Repository**: The repository layer component for all approval-related database operations.
- **Router**: A FastAPI APIRouter component that validates incoming HTTP requests and delegates to the appropriate service.
- **JWT**: JSON Web Token used for stateless authentication (access token + refresh token pair).
- **RBAC**: Role-Based Access Control governing what each role may perform.
- **USER**: A role with permission to create expenses and view their own data.
- **MANAGER**: A role with permission to approve or reject expenses and view reports.
- **ADMIN**: A role with full system access including all USER and MANAGER permissions.
- **PENDING_APPROVAL**: The expense status assigned when an expense amount exceeds 5000 and awaits manager or admin review.
- **APPROVED**: The expense status after a MANAGER or ADMIN approves a PENDING_APPROVAL expense.
- **REJECTED**: The expense status after a MANAGER or ADMIN rejects a PENDING_APPROVAL expense with a rejection reason.
- **BudgetExceededException**: The custom exception raised (HTTP 400) when adding a new expense would cause the user's monthly budget for a category to be exceeded.
- **Recurring_Expense**: An expense that auto-generates a new occurrence on a weekly or monthly schedule.
- **Login_History**: A record persisted for every login attempt, storing user ID, timestamp, IP address, device, browser, and outcome status.
- **AsyncSession**: SQLAlchemy's async database session used exclusively throughout the application.
- **Middleware**: FastAPI middleware components that log requests/responses, attach request IDs, and handle exceptions globally.
- **StreamingResponse**: FastAPI's streaming HTTP response used to deliver CSV export files to the client.

---

## Requirements

### Requirement 1: Project Structure and Configuration

**User Story:** As a developer, I want a well-structured project with environment-based configuration, so that the application is maintainable, secure, and deployable across environments.

#### Acceptance Criteria

1. THE System SHALL organize source code under the directory layout: `app/api/{auth,users,expenses,categories,budgets,reports,approvals}/`, `app/services/`, `app/repositories/`, `app/schemas/`, `app/models/`, `app/database/`, `app/core/`, `app/dependencies/`, `app/exceptions/`, `app/utils/`, `tests/`, `middleware/`, `logs/`, and `main.py`.
2. THE System SHALL read all secrets and configuration values exclusively from environment variables or a `.env` file, and SHALL NOT hardcode any secret, credential, or environment-specific value in source code.
3. THE System SHALL expose the following required environment variables: `DATABASE_URL`, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, and `REFRESH_TOKEN_EXPIRE_DAYS`.
4. THE System SHALL declare all runtime dependencies in a `requirements.txt` file containing: `fastapi`, `uvicorn`, `sqlalchemy`, `asyncpg`, `alembic`, `pydantic`, `pydantic-settings`, `python-jose`, `passlib`, `bcrypt`, `python-multipart`, `email-validator`, `pytest`, `pytest-asyncio`, `httpx`, `pandas`, `openpyxl`, `python-dotenv`, and `loguru`.
5. THE System SHALL use Alembic for all database schema migrations, and SHALL NOT apply schema changes directly outside of migration scripts.
6. THE System SHALL provide a `main.py` entry point that mounts all routers, registers middleware, and configures global exception handlers.

---

### Requirement 2: Database Models

**User Story:** As a developer, I want clearly defined SQLAlchemy ORM models, so that the database schema accurately reflects all business entities.

#### Acceptance Criteria

1. THE System SHALL define a `users` table with columns: `id` (UUID or integer primary key), `username` (unique, not null), `email` (unique, not null), `password_hash` (not null), `role` (enum: USER, MANAGER, ADMIN; not null), `is_active` (boolean, default true), `created_at` (timestamp with timezone), and `updated_at` (timestamp with timezone, auto-updated on change).
2. THE System SHALL define a `login_history` table with columns: `id`, `user_id` (foreign key → users.id), `login_time` (timestamp with timezone), `ip_address`, `device`, `browser`, and `status` (e.g., SUCCESS or FAILED).
3. THE System SHALL define a `categories` table with columns: `id`, `user_id` (foreign key → users.id), `name` (not null), `description`, and `is_active` (boolean, default true).
4. THE System SHALL define an `expenses` table with columns: `id`, `user_id` (foreign key → users.id), `category_id` (foreign key → categories.id), `title` (not null), `description`, `amount` (numeric, not null), `expense_date` (date, not null), `payment_method`, `status` (enum: PENDING_APPROVAL, APPROVED, REJECTED, COMPLETED; not null), `tag`, `is_recurring` (boolean, default false), `created_at`, and `updated_at`.
5. THE System SHALL define a `budgets` table with columns: `id`, `user_id` (foreign key → users.id), `category_id` (foreign key → categories.id), `monthly_limit` (numeric, not null), `month` (integer 1–12, not null), `year` (integer, not null), `spent_amount` (numeric, default 0), and `remaining_amount` (numeric, computed or maintained as `monthly_limit − spent_amount`).
6. THE System SHALL define a `recurring_expenses` table with columns: `id`, `expense_id` (foreign key → expenses.id), `frequency` (enum: WEEKLY, MONTHLY; not null), `next_run_date` (date, not null), and `last_run_date` (date, nullable).
7. THE System SHALL define an `approvals` table with columns: `id`, `expense_id` (foreign key → expenses.id, unique), `approver_id` (foreign key → users.id, nullable until acted upon), `status` (enum: PENDING, APPROVED, REJECTED; not null, default PENDING), `rejection_reason` (text, nullable), `approved_at` (timestamp with timezone, nullable), and `created_at` (timestamp with timezone).
8. THE System SHALL use SQLAlchemy 2.0 declarative models with full type annotations and include docstrings on every model class.

---

### Requirement 3: Authentication

**User Story:** As a user, I want to register and log in securely, so that my account and data are protected and I can access the API with a valid token.

#### Acceptance Criteria

1. WHEN a `POST /auth/register` request is received with a unique `username`, unique `email`, and a password of at least 8 characters, THE Auth_Module SHALL hash the password using bcrypt, persist the user with role USER, and return the created user's public profile (excluding `password_hash`).
2. IF a `POST /auth/register` request is received with an `email` or `username` that already exists in the database, THEN THE Auth_Module SHALL return HTTP 400 with `error_code: "USER_ALREADY_EXISTS"` and SHALL NOT expose any database error details.
3. WHEN a `POST /auth/login` request is received with valid credentials, THE Auth_Module SHALL verify the password hash, generate a JWT access token and a JWT refresh token, persist a `login_history` record with status SUCCESS, and return both tokens.
4. WHEN a `POST /auth/login` request is received, THE Auth_Module SHALL persist a `login_history` record regardless of whether authentication succeeds or fails, recording the IP address, device, browser, and outcome status.
5. IF a `POST /auth/login` request is received with invalid credentials or for an inactive user, THEN THE Auth_Module SHALL return HTTP 401 with `error_code: "INVALID_CREDENTIALS"` and SHALL NOT reveal whether the username or password was incorrect.
6. WHEN a `POST /auth/refresh` request is received with a valid, non-expired refresh token, THE Auth_Module SHALL issue a new access token.
7. IF a `POST /auth/refresh` request is received with an expired or invalid refresh token, THEN THE Auth_Module SHALL return HTTP 401 with `error_code: "INVALID_TOKEN"`.
8. WHEN a `POST /auth/logout` request is received with a valid access token, THE Auth_Module SHALL invalidate the session and return HTTP 200.
9. WHEN a `GET /auth/me` request is received with a valid access token, THE Auth_Module SHALL return the authenticated user's public profile.
10. THE Auth_Module SHALL sign all JWT tokens using the `SECRET_KEY` environment variable and SHALL respect the `ACCESS_TOKEN_EXPIRE_MINUTES` and `REFRESH_TOKEN_EXPIRE_DAYS` expiry settings.

---

### Requirement 4: Role-Based Access Control (RBAC)

**User Story:** As a system administrator, I want role-based access control enforced on every endpoint, so that users can only perform actions permitted by their role.

#### Acceptance Criteria

1. THE System SHALL enforce role checks via FastAPI dependency injection on every protected endpoint, and SHALL NOT duplicate role-checking logic inside service or repository layers.
2. WHILE a request is authenticated with role USER, THE System SHALL permit the user to create expenses, view their own expenses, manage their own categories, and view their own budgets only.
3. WHILE a request is authenticated with role MANAGER, THE System SHALL permit all USER actions plus: viewing all expenses, approving or rejecting PENDING_APPROVAL expenses, and viewing reports.
4. WHILE a request is authenticated with role ADMIN, THE System SHALL permit all MANAGER actions plus: full user management and unrestricted access to all resources.
5. IF a request is received for a resource or action that the authenticated user's role does not permit, THEN THE System SHALL return HTTP 403 with `error_code: "FORBIDDEN"`.
6. IF a request is received for a protected endpoint without a valid JWT access token, THEN THE System SHALL return HTTP 401 with `error_code: "UNAUTHORIZED"`.

---

### Requirement 5: Category Management

**User Story:** As a user, I want to create and manage expense categories, so that I can organize my expenses meaningfully.

#### Acceptance Criteria

1. WHEN a `POST /categories` request is received with a valid name from an authenticated user, THE Category_Repository SHALL persist a new category linked to that user and return the created category.
2. WHEN a `GET /categories` request is received from an authenticated user, THE System SHALL return all active categories belonging to that user.
3. WHEN a `GET /categories/{id}` request is received from an authenticated user, THE System SHALL return the category with the given ID if it belongs to the authenticated user.
4. IF a `GET /categories/{id}` request is received for a category ID that does not exist or does not belong to the authenticated user, THEN THE System SHALL return HTTP 404 with `error_code: "NOT_FOUND"`.
5. WHEN a `PUT /categories/{id}` request is received with updated fields from the category's owner, THE Category_Repository SHALL update the category and return the updated record.
6. WHEN a `DELETE /categories/{id}` request is received from the category's owner, THE System SHALL set `is_active = false` on the category (soft delete) and return HTTP 200.

---

### Requirement 6: Expense Management

**User Story:** As a user, I want to create, view, update, and delete my expenses, so that I can maintain an accurate record of my spending.

#### Acceptance Criteria

1. WHEN a `POST /expenses` request is received from an authenticated user with valid expense data (title, amount > 0, expense_date, category_id belonging to the user), THE Expense_Service SHALL validate the budget, apply the approval rule, persist the expense, and return the created expense.
2. WHEN a `GET /expenses` request is received from an authenticated user, THE System SHALL return a paginated list of that user's expenses, supporting optional filters: `category_id`, `start_date`, `end_date`, `status`, and `tag`, and supporting sort order by `expense_date` or `amount`.
3. WHILE a request is authenticated with role MANAGER or ADMIN, THE System SHALL include expenses from all users when responding to `GET /expenses`.
4. WHEN a `GET /expenses/{id}` request is received, THE System SHALL return the expense if the authenticated user owns it or has MANAGER/ADMIN role.
5. IF a `GET /expenses/{id}` request is received for an expense ID that does not exist or that the user does not have access to, THEN THE System SHALL return HTTP 404 with `error_code: "NOT_FOUND"`.
6. WHEN a `PUT /expenses/{id}` request is received from the expense owner with updated fields, THE Expense_Service SHALL re-validate the budget and approval rule with the updated amount, update the expense record, and return the updated expense.
7. WHEN a `DELETE /expenses/{id}` request is received from the expense owner or an ADMIN, THE System SHALL permanently delete the expense record and return HTTP 200.
8. IF a `POST /expenses` or `PUT /expenses/{id}` request is received with an `amount` value of 0 or less, THEN THE System SHALL return HTTP 422 with a descriptive validation error.

---

### Requirement 7: Approval Workflow

**User Story:** As a manager, I want to review and act on large expense submissions, so that spending above the threshold is controlled and auditable.

#### Acceptance Criteria

1. WHEN an expense is created or updated with an `amount` greater than 5000, THE Expense_Service SHALL set the expense `status` to PENDING_APPROVAL and SHALL create a corresponding `approvals` record with `status = PENDING`.
2. WHEN a `GET /approvals` request is received from an authenticated MANAGER or ADMIN, THE System SHALL return all approval records with `status = PENDING`.
3. WHEN a `PUT /approvals/{id}` request is received from an authenticated MANAGER or ADMIN with `status = APPROVED`, THE Approval_Service SHALL update the approval record to APPROVED, set `approved_at` to the current timestamp, and update the linked expense `status` to APPROVED.
4. WHEN a `PUT /approvals/{id}` request is received from an authenticated MANAGER or ADMIN with `status = REJECTED` and a non-empty `rejection_reason`, THE Approval_Service SHALL update the approval record to REJECTED, store the `rejection_reason`, and update the linked expense `status` to REJECTED.
5. IF a `PUT /approvals/{id}` request is received with `status = REJECTED` but no `rejection_reason` or an empty `rejection_reason`, THEN THE Approval_Service SHALL return HTTP 400 with `error_code: "REJECTION_REASON_REQUIRED"`.
6. IF a `PUT /approvals/{id}` request is received from a USER role, THEN THE System SHALL return HTTP 403 with `error_code: "FORBIDDEN"`.
7. WHEN an expense `amount` is less than or equal to 5000, THE Expense_Service SHALL set the expense `status` to COMPLETED and SHALL NOT create an approval record.

---

### Requirement 8: Budget Enforcement

**User Story:** As a user, I want my budget limits to be enforced automatically, so that I cannot overspend a category without being notified.

#### Acceptance Criteria

1. WHEN a `POST /budgets` request is received from an authenticated user with a valid `category_id`, `monthly_limit` > 0, `month` (1–12), and `year`, THE Budget_Service SHALL persist the budget record and return it.
2. WHEN a `GET /budgets` request is received from an authenticated user, THE System SHALL return all budget records for that user, including current `spent_amount` and `remaining_amount`.
3. WHEN a `PUT /budgets/{id}` request is received from the budget owner with an updated `monthly_limit`, THE Budget_Service SHALL update the budget and recalculate `remaining_amount`.
4. WHEN a new expense is submitted via `POST /expenses` or `PUT /expenses/{id}`, THE Budget_Service SHALL retrieve the budget record for the expense's `category_id`, `month`, and `year` (derived from `expense_date`).
5. IF a budget record exists for the category and period AND `spent_amount + new_expense_amount > monthly_limit`, THEN THE Budget_Service SHALL raise `BudgetExceededException` and THE System SHALL return HTTP 400 with `error_code: "BUDGET_EXCEEDED"`, and SHALL NOT persist the expense.
6. WHEN an expense is successfully persisted and a matching budget record exists, THE Budget_Service SHALL increment `spent_amount` by the expense `amount` and decrement `remaining_amount` accordingly.
7. WHERE no budget record exists for a given category and period, THE System SHALL permit the expense without budget validation.

---

### Requirement 9: Recurring Expenses

**User Story:** As a user, I want to mark an expense as recurring, so that the system automatically generates future occurrences without manual re-entry.

#### Acceptance Criteria

1. WHEN a `POST /expenses` request is received with `is_recurring = true` and a `frequency` of WEEKLY or MONTHLY, THE Expense_Service SHALL create the expense and persist a `recurring_expenses` record with the appropriate `next_run_date` computed from `expense_date`.
2. WHEN the System processes recurring expenses (e.g., via a scheduled task or endpoint), THE System SHALL create a new expense record for each `recurring_expenses` entry whose `next_run_date` is on or before the current date, copying all fields from the original expense.
3. WHEN a new occurrence of a recurring expense is generated, THE System SHALL update the `recurring_expenses` record: set `last_run_date` to `next_run_date` and compute the new `next_run_date` by adding 7 days (WEEKLY) or 1 calendar month (MONTHLY).
4. WHEN a recurring expense occurrence is generated, THE Expense_Service SHALL apply the same budget validation and approval rules as for any manually created expense.

---

### Requirement 10: Reports and Analytics

**User Story:** As a manager or admin, I want to view filtered expense reports and analytics, so that I can understand spending patterns across the organisation.

#### Acceptance Criteria

1. WHEN a `GET /reports` request is received from an authenticated MANAGER or ADMIN, THE Report_Service SHALL aggregate and return: total expense amount, total transaction count, spending breakdown by category, spending breakdown by user, and spending breakdown by month, applying any supplied filters.
2. THE Report_Service SHALL support the following optional query filters for `GET /reports`: `username`, `category_id`, `start_date`, and `end_date`.
3. WHEN a `GET /reports/export` request is received from an authenticated MANAGER or ADMIN, THE Report_Service SHALL generate a CSV file containing all expense records matching the supplied filters and return it as a `StreamingResponse` with `Content-Disposition: attachment; filename="expenses_export.csv"`.
4. IF a `GET /reports` or `GET /reports/export` request is received from a USER role, THEN THE System SHALL return HTTP 403 with `error_code: "FORBIDDEN"`.
5. WHEN no expenses match the supplied filters on `GET /reports`, THE Report_Service SHALL return an analytics summary with all numeric values set to 0 and empty breakdown lists, rather than an error.

---

### Requirement 11: Error Handling

**User Story:** As an API consumer, I want consistent, safe error responses, so that I can handle errors programmatically without receiving sensitive internal details.

#### Acceptance Criteria

1. THE System SHALL define the following custom exception hierarchy: `BaseAppException` (base), `NotFoundException` (HTTP 404), `ValidationException` (HTTP 422), `UnauthorizedException` (HTTP 401), `ApprovalException` (HTTP 400), and `BudgetExceededException` (HTTP 400).
2. WHEN any unhandled exception occurs, THE System SHALL catch it in the global exception middleware, log the full traceback internally, and return HTTP 500 with body `{"success": false, "message": "Internal server error.", "error_code": "INTERNAL_ERROR"}` without exposing any stack trace, SQL error, or internal detail to the client.
3. WHEN any custom application exception is raised, THE System SHALL return the mapped HTTP status code and a response body with fields `success` (false), `message` (human-readable description), and `error_code` (machine-readable string).
4. THE System SHALL never include SQL error messages, ORM exception details, or Python tracebacks in any HTTP response body.
5. THE System SHALL use a consistent error response schema (`success`, `message`, `error_code`) for all error conditions across all endpoints.

---

### Requirement 12: Logging

**User Story:** As an operator, I want comprehensive structured logs, so that I can monitor the system, audit security events, and diagnose issues.

#### Acceptance Criteria

1. THE System SHALL write all logs to `logs/application.log` using the Loguru library, with log rotation configured to prevent unbounded file growth.
2. THE System SHALL log every login attempt at INFO level, recording: username, IP address, device, browser, and outcome (SUCCESS or FAILED).
3. THE System SHALL log every approval and rejection action at INFO level, recording: approver identity, expense ID, action taken, and timestamp.
4. THE System SHALL log every unhandled exception and application error at ERROR level, including the full traceback.
5. THE System SHALL log every inbound API request and outbound response at INFO level, including: HTTP method, path, status code, and duration in milliseconds.
6. THE System SHALL assign a unique `request_id` (UUID) to each inbound request and include it in every log entry and in the `X-Request-ID` response header.

---

### Requirement 13: Middleware

**User Story:** As an operator, I want middleware that logs, traces, and handles errors consistently, so that every request is observable and errors are always handled safely.

#### Acceptance Criteria

1. THE System SHALL register a request-logging middleware that intercepts every inbound request, records the `request_id`, method, path, and start time, then records the status code and elapsed duration after the response is produced.
2. THE System SHALL register a global exception-handling middleware that catches any exception not caught by a route handler and returns the standard error response format without propagating internal details.
3. THE System SHALL attach the `X-Request-ID` header to every HTTP response, using the unique `request_id` generated for that request.
4. THE System SHALL register all middleware components in `main.py` before any route is mounted.

---

### Requirement 14: API Documentation (Swagger/OpenAPI)

**User Story:** As a frontend developer, I want complete, accurate Swagger documentation for every endpoint, so that I can integrate the API without reading the source code.

#### Acceptance Criteria

1. THE System SHALL document every endpoint with: an operation `summary`, a detailed `description`, a `response_model`, all applicable HTTP status codes, and at least one request/response example.
2. THE System SHALL expose the interactive Swagger UI at `/docs` and the OpenAPI JSON schema at `/openapi.json`.
3. THE System SHALL declare `tags` on every router so endpoints are grouped logically in the Swagger UI (e.g., Auth, Expenses, Categories, Budgets, Approvals, Reports).
4. THE System SHALL include Pydantic V2 schema examples (`model_config` with `json_schema_extra`) on all request and response schemas so Swagger displays representative payloads.

---

### Requirement 15: Testing

**User Story:** As a developer, I want a comprehensive automated test suite, so that regressions are caught before deployment and the codebase meets the 90%+ coverage target.

#### Acceptance Criteria

1. THE System SHALL implement tests using pytest, pytest-asyncio, and httpx with an async test client targeting the FastAPI application.
2. THE System SHALL achieve a minimum of 90% code coverage as measured by pytest-cov across all modules in the `app/` directory.
3. THE System SHALL include, for every API endpoint, at least: one positive (happy-path) test, one negative (invalid-input) test, one unauthorized-access test, and one forbidden-role test.
4. THE System SHALL test all custom exception types to verify they return the correct HTTP status code and `error_code` value.
5. THE System SHALL test the budget enforcement rule: a test that verifies submitting an expense that would exceed the monthly limit returns HTTP 400 with `error_code: "BUDGET_EXCEEDED"`.
6. THE System SHALL test the approval trigger rule: a test that verifies creating an expense with `amount > 5000` sets `status = PENDING_APPROVAL` and creates an approval record.
7. THE System SHALL test the round-trip serialization of all Pydantic schemas: for every schema class, serializing a model instance to JSON and deserializing it back SHALL produce an equivalent object.
8. THE System SHALL isolate tests from the production database by using a separate test database or SQLite in-memory database via dependency override.
