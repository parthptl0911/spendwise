"""
app/exceptions/exceptions.py

Custom exception hierarchy for SpendWise.

All application exceptions inherit from BaseAppException. Each subclass
maps to a specific HTTP status code and machine-readable error_code.

Design principles:
  - NEVER expose SQL errors, tracebacks, or internal details to the client.
  - All exceptions return: {"success": false, "message": "...", "error_code": "..."}
  - Global exception handlers in main.py convert these to HTTP responses.
  - The bare Exception handler catches everything else and returns HTTP 500.
"""
from __future__ import annotations


class BaseAppException(Exception):
    """Base class for all SpendWise application exceptions.

    Every subclass maps to a specific HTTP status code and returns a
    standardized error response body. Internal details are never forwarded
    to the API client.

    Args:
        status_code: HTTP status code to return (e.g., 400, 401, 403, 404, 422).
        message:     Human-readable error description (shown to API consumers).
        error_code:  Machine-readable code for programmatic error handling.
    """

    def __init__(self, status_code: int, message: str, error_code: str) -> None:
        self.status_code = status_code
        self.message = message
        self.error_code = error_code
        super().__init__(message)


class NotFoundException(BaseAppException):
    """Raised when a requested resource does not exist or is inaccessible.

    Returns HTTP 404 with error_code NOT_FOUND.

    Use when:
      - A record with the given ID is not in the database.
      - A user attempts to access another user's resource (return 404, not 403,
        to avoid leaking the existence of the resource).
    """

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(404, message, "NOT_FOUND")


class ValidationException(BaseAppException):
    """Raised for business-level validation failures beyond Pydantic schema checks.

    Returns HTTP 422 with error_code VALIDATION_ERROR.

    Use when:
      - A field value is syntactically valid but semantically invalid
        (e.g., expense_date in the future when not allowed).
    """

    def __init__(self, message: str = "Validation failed.") -> None:
        super().__init__(422, message, "VALIDATION_ERROR")


class UnauthorizedException(BaseAppException):
    """Raised when authentication fails or a token is missing/invalid/expired.

    Returns HTTP 401.

    Common error codes:
      - UNAUTHORIZED        — No valid token provided.
      - INVALID_CREDENTIALS — Username/password incorrect or account inactive.
      - INVALID_TOKEN       — Token is expired, malformed, or signature invalid.
    """

    def __init__(
        self,
        message: str = "Authentication required.",
        error_code: str = "UNAUTHORIZED",
    ) -> None:
        super().__init__(401, message, error_code)


class ForbiddenException(BaseAppException):
    """Raised when an authenticated user lacks permission for the requested action.

    Returns HTTP 403 with error_code FORBIDDEN.

    Use when the user is authenticated but their role does not permit the action.
    Do NOT use when the resource does not exist — use NotFoundException instead
    to avoid leaking resource existence to unauthorized callers.
    """

    def __init__(self, message: str = "Access denied.") -> None:
        super().__init__(403, message, "FORBIDDEN")


class ConflictException(BaseAppException):
    """Raised when a uniqueness constraint would be violated.

    Returns HTTP 400.

    Common error codes:
      - USER_ALREADY_EXISTS — Registration attempted with a duplicate email/username.
      - CONFLICT            — Generic uniqueness violation.
    """

    def __init__(
        self,
        message: str = "A conflict occurred.",
        error_code: str = "CONFLICT",
    ) -> None:
        super().__init__(400, message, error_code)


class ApprovalException(BaseAppException):
    """Raised for approval workflow violations.

    Returns HTTP 400.

    Common error codes:
      - REJECTION_REASON_REQUIRED — Rejected approval submitted without a reason.
      - APPROVAL_ALREADY_PROCESSED — Attempt to act on an already-resolved approval.
    """

    def __init__(
        self,
        message: str = "Approval workflow error.",
        error_code: str = "APPROVAL_ERROR",
    ) -> None:
        super().__init__(400, message, error_code)


class BudgetExceededException(BaseAppException):
    """Raised when an expense would push a category's spending over the monthly limit.

    Returns HTTP 400 with error_code BUDGET_EXCEEDED.

    The expense is NOT persisted when this exception is raised.
    The client should inform the user that the budget limit has been reached.
    """

    def __init__(
        self,
        message: str = "This expense exceeds the monthly budget limit for this category.",
    ) -> None:
        super().__init__(400, message, "BUDGET_EXCEEDED")


# ---------------------------------------------------------------------------
# Invitation exceptions (Part 1 — invitation-only registration)
# ---------------------------------------------------------------------------

class InvitationExpiredException(BaseAppException):
    """Raised when a user attempts to use an invitation token that has expired.

    Returns HTTP 400 with error_code INVITATION_EXPIRED.
    """

    def __init__(
        self,
        message: str = "This invitation link has expired.",
    ) -> None:
        super().__init__(400, message, "INVITATION_EXPIRED")


class InvitationUsedException(BaseAppException):
    """Raised when a user attempts to use an invitation token that was already used.

    Returns HTTP 400 with error_code INVITATION_ALREADY_USED.
    """

    def __init__(
        self,
        message: str = "This invitation link has already been used.",
    ) -> None:
        super().__init__(400, message, "INVITATION_ALREADY_USED")


class InvitationNotFoundException(BaseAppException):
    """Raised when an invitation token does not exist in the system.

    Returns HTTP 404 with error_code INVITATION_NOT_FOUND.
    """

    def __init__(
        self,
        message: str = "Invitation not found.",
    ) -> None:
        super().__init__(404, message, "INVITATION_NOT_FOUND")


# ---------------------------------------------------------------------------
# Recurring expense exceptions (Part 2 — recurring expense module)
# ---------------------------------------------------------------------------

class RecurringExpenseException(BaseAppException):
    """General recurring expense workflow error.

    Returns HTTP 400 with error_code RECURRING_EXPENSE_ERROR.
    """

    def __init__(
        self,
        message: str = "Recurring expense error.",
        error_code: str = "RECURRING_EXPENSE_ERROR",
    ) -> None:
        super().__init__(400, message, error_code)


class DuplicateRecurringException(BaseAppException):
    """Raised when attempting to create a second recurring config for an expense.

    Returns HTTP 409 with error_code DUPLICATE_RECURRING.
    """

    def __init__(
        self,
        message: str = "A recurring schedule already exists for this expense.",
    ) -> None:
        super().__init__(409, message, "DUPLICATE_RECURRING")


class InvalidFrequencyException(BaseAppException):
    """Raised when an unrecognized recurrence frequency is provided.

    Returns HTTP 422 with error_code INVALID_FREQUENCY.
    """

    def __init__(
        self,
        message: str = "Invalid recurrence frequency.",
    ) -> None:
        super().__init__(422, message, "INVALID_FREQUENCY")
