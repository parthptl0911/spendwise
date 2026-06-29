"""
app/main.py

SpendWise FastAPI application entry point.

Responsibilities:
  1. Create the FastAPI app instance.
  2. Configure Loguru structured logging.
  3. Register middleware (ExceptionMiddleware → RequestLoggingMiddleware).
  4. Mount all API routers.
  5. Register global exception handlers.

New routers (Phase 2 enhancements):
  - /admin       : invitation management (Admin only)
  - /recurring-expenses : recurring expense CRUD + processing
  - /users/profile      : self-service profile management
  - /users/login-history: login history viewer
  - /auth/invitation    : invitation validation
  - /auth/complete-registration : invitation-based registration
"""
from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from app.api.admin.router import router as admin_router
from app.api.approvals.router import router as approvals_router
from app.api.auth.router import router as auth_router
from app.api.budgets.router import router as budgets_router
from app.api.categories.router import router as categories_router
from app.api.expenses.router import router as expenses_router
from app.api.recurring.router import router as recurring_router
from app.api.reports.router import router as reports_router
from app.api.users.router import router as users_router
from app.core.config import configure_logging
from app.exceptions.exceptions import BaseAppException
from middleware.exception_middleware import ExceptionMiddleware
from middleware.logging_middleware import RequestLoggingMiddleware

# ---------------------------------------------------------------------------
# Configure structured logging
# ---------------------------------------------------------------------------
configure_logging()

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title="SpendWise API",
    description=(
        "Production-grade family expense management backend. "
        "Invitation-only registration. "
        "Manages users, expenses, categories, budgets, approvals, "
        "recurring expenses, and analytics."
    ),
    version="1.1.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# Middleware — outermost first
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.add_middleware(ExceptionMiddleware)
app.add_middleware(RequestLoggingMiddleware)

# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------

@app.exception_handler(BaseAppException)
async def app_exception_handler(
    request: Request, exc: BaseAppException
) -> JSONResponse:
    """Convert any BaseAppException subclass to a standardized JSON error response."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.bind(request_id=request_id).warning(
        f"AppException [{exc.error_code}] on {request.method} {request.url.path}: "
        f"{exc.message}"
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic V2 request validation errors with a consistent shape."""
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    field = " → ".join(str(loc) for loc in first_error.get("loc", []))
    msg = first_error.get("msg", "Validation error.")
    message = f"Validation error on field '{field}': {msg}" if field else msg
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": message,
            "error_code": "VALIDATION_ERROR",
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all: log full traceback, return safe 500."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.bind(request_id=request_id).error(
        f"Unhandled exception on {request.method} {request.url.path}: {exc}",
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "Internal server error.",
            "error_code": "INTERNAL_ERROR",
        },
    )

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth_router,       prefix="/auth",               tags=["Auth"])
app.include_router(users_router,      prefix="/users",              tags=["Users"])
app.include_router(categories_router, prefix="/categories",         tags=["Categories"])
app.include_router(expenses_router,   prefix="/expenses",           tags=["Expenses"])
app.include_router(budgets_router,    prefix="/budgets",            tags=["Budgets"])
app.include_router(approvals_router,  prefix="/approvals",          tags=["Approvals"])
app.include_router(reports_router,    prefix="/reports",            tags=["Reports"])
app.include_router(admin_router,      prefix="/admin",              tags=["Admin"])
app.include_router(recurring_router,  prefix="/recurring-expenses", tags=["Recurring"])


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"], summary="Health check")
async def health() -> dict:
    """Return service health status."""
    return {"status": "ok", "service": "SpendWise API", "version": "1.1.0"}
