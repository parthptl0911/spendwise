"""
app/models

SpendWise ORM models package.

Import all models here so Base.metadata is fully populated before
Alembic autogenerate runs. Order matters — import base first,
then models in FK dependency order.
"""
from app.models.base import Base, TimestampMixin  # noqa: F401
from app.models.user import User, UserRole  # noqa: F401
from app.models.login_history import LoginHistory, LoginStatus  # noqa: F401
from app.models.category import Category  # noqa: F401
from app.models.expense import Expense, ExpenseStatus  # noqa: F401
from app.models.budget import Budget  # noqa: F401
from app.models.budget_request import BudgetIncreaseRequest, BudgetIncreaseStatus  # noqa: F401
from app.models.recurring_expense import RecurringExpense, RecurringFrequency  # noqa: F401
from app.models.approval import Approval, ApprovalStatus  # noqa: F401
from app.models.invitation import UserInvitation  # noqa: F401

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
    "UserRole",
    "LoginHistory",
    "LoginStatus",
    "Category",
    "Expense",
    "ExpenseStatus",
    "Budget",
    "RecurringExpense",
    "RecurringFrequency",
    "Approval",
    "ApprovalStatus",
    "UserInvitation",
]
