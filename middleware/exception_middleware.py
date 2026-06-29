"""
middleware/exception_middleware.py

Global exception-handling middleware for SpendWise.

Catches any exception that escapes the route handlers.
Logs the full traceback internally.
Returns a safe HTTP 500 JSON response — never exposing internal details.

Registered as the outermost middleware in main.py so it wraps everything.
"""
from __future__ import annotations

from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class ExceptionMiddleware(BaseHTTPMiddleware):
    """Middleware that catches all unhandled exceptions.

    Provides a last-resort safety net: if an exception somehow escapes
    the FastAPI exception handlers, this middleware catches it, logs the
    full traceback at ERROR level, and returns a safe HTTP 500 response.

    Client NEVER receives:
      - Stack traces
      - SQL error messages
      - Internal exception details
      - Python error types

    Always returns:
      {"success": false, "message": "Internal server error.", "error_code": "INTERNAL_ERROR"}
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """Wrap the request cycle in an exception safety net.

        Args:
            request:   The incoming Starlette Request.
            call_next: The next middleware/handler callable.

        Returns:
            Either the normal response, or a safe HTTP 500 response on failure.
        """
        try:
            return await call_next(request)
        except Exception as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            # Log full traceback internally — never sent to client
            logger.bind(request_id=request_id).error(
                f"Unhandled exception on {request.method} {request.url.path}: {exc}",
                exc_info=True,
            )
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "message": "Internal server error.",
                    "error_code": "INTERNAL_ERROR",
                },
            )
