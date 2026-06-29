# SPENDWISE

## Project Vision

SpendWise is a production-grade family expense management backend.

The system manages:

- Users
- Expenses
- Categories
- Budgets
- Approvals
- Reports
- Analytics
- CSV Exports

The backend must be ready to integrate with:

- React
- Angular
- Flutter
- Mobile Apps

Swagger is used during development.

---

# Business Goal

Allow families or teams to:

- Track expenses
- Monitor budgets
- Approve large expenses
- Generate reports
- Analyze spending patterns

---

# Core Business Rules

## Rule 1

Expense amount > ₹5000

THEN:

- status = PENDING_APPROVAL
- create approval entry

---

## Rule 2

Manager/Admin may:

- approve
- reject

Rejection requires:

- rejection_reason

---

## Rule 3

Budget cannot be exceeded.

If:

current_spent + new_expense > monthly_limit

Raise:

BudgetExceededException

---

# User Roles

USER

- create expenses
- view own expenses

MANAGER

- approve expenses
- view reports

ADMIN

- full access

---

# System Modules

1. Authentication
2. Users
3. Categories
4. Expenses
5. Budgets
6. Recurring Expenses
7. Approvals
8. Reports
9. CSV Export
10. Analytics

---

# Technology Stack

FastAPI

PostgreSQL

SQLAlchemy Async

Pydantic V2

JWT

Alembic

Pytest

---

# Architecture

Router
↓
Service
↓
Repository
↓
Database

---

# Service Responsibilities

Business rules.

Calculations.

Approval logic.

Analytics.

Never write SQL.

---

# Repository Responsibilities

Database operations.

Queries.

CRUD.

Never calculate totals.

---

# Router Responsibilities

Request validation.

Dependency injection.

Response generation.

No business logic.

---

# Async Rule

Everything must use:

async def

await

AsyncSession

No synchronous code.

---

# Error Handling

Never expose:

- SQL errors
- Tracebacks
- Internal exceptions

Always return:

{
    "success": false,
    "message": "...",
    "error_code": "..."
}

---

# Logging

Log:

- Login attempts
- Exceptions
- Approvals
- API calls

---

# Testing

Every API requires:

- Positive tests
- Negative tests
- Unauthorized tests
- Validation tests

Target:

90%+ coverage.

---

# Coding Standards

- Type hints.
- Docstrings.
- Comments.
- PEP8.
- SOLID principles.

---

# Project Goal

Production-ready backend suitable for real companies.