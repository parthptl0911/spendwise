"""
middleware/logging_middleware.py

Request logging middleware for SpendWise.

Assigns a unique UUID request_id to every inbound request.
Logs the method, path, status code, and duration for every request.
Attaches the X-Request-ID header to every response.

This middleware is registered AFTER ExceptionMiddleware in main.py
so that request_id is available to the exception handler.
"""
from __future__ import annotations

import time
import uuid

from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware that logs every HTTP request/response cycle.

    For each request:
      1. Generates a unique request_id (UUID v4).
      2. Attaches it to request.state.request_id for use by route handlers.
      3. Logs the incoming request (method + path).
      4. Calls the next middleware/handler.
      5. Logs the response (status code + duration in ms).
      6. Adds X-Request-ID header to the response.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """Process a request through the logging cycle.

        Args:
            request:   The incoming Starlette Request.
            call_next: The next middleware/handler callable.

        Returns:
            The response with X-Request-ID header attached.
        """
        # Generate and attach request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        start_time = time.perf_counter()

        # Log incoming request (bind request_id for structured logging)
        with logger.contextualize(request_id=request_id):
            logger.info(f"→ {request.method} {request.url.path}")

            response = await call_next(request)

            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.info(
                f"← {response.status_code} {request.method} {request.url.path} "
                f"[{duration_ms:.1f}ms]"
            )

        # Attach request ID to response for client-side tracing
        response.headers["X-Request-ID"] = request_id
        return response
