"""
app/exceptions

SpendWise custom exception package.
Import exceptions from here for consistent access across the codebase.
"""
from app.exceptions.exceptions import (
    ApprovalException,
    BaseAppException,
    BudgetExceededException,
    ConflictException,
    DuplicateRecurringException,
    ForbiddenException,
    InvalidFrequencyException,
    InvitationExpiredException,
    InvitationNotFoundException,
    InvitationUsedException,
    NotFoundException,
    RecurringExpenseException,
    UnauthorizedException,
    ValidationException,
)

__all__ = [
    "BaseAppException",
    "NotFoundException",
    "ValidationException",
    "UnauthorizedException",
    "ForbiddenException",
    "ConflictException",
    "ApprovalException",
    "BudgetExceededException",
    "InvitationExpiredException",
    "InvitationUsedException",
    "InvitationNotFoundException",
    "RecurringExpenseException",
    "DuplicateRecurringException",
    "InvalidFrequencyException",
]
