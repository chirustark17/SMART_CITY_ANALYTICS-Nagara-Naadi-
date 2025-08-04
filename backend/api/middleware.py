"""
Custom middleware for Smart City Analytics API
"""

import time
import logging
import json
from datetime import datetime
from typing import Callable, Optional
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import uuid

# Configure logging
logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request logging and monitoring"""

    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.start_time = time.time()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid.uuid4())[:8]

        # Start timing
        start_time = time.time()

        # Log request
        logger.info(f"[{request_id}] {request.method} {request.url.path} - Start")

        # Add request ID to headers
        request.state.request_id = request_id

        try:
            # Process request
            response = await call_next(request)

            # Calculate processing time
            process_time = time.time() - start_time

            # Add custom headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(round(process_time, 4))

            # Log response
            logger.info(
                f"[{request_id}] {request.method} {request.url.path} - "
                f"{response.status_code} - {process_time:.4f}s"
            )

            return response

        except Exception as e:
            # Calculate processing time
            process_time = time.time() - start_time

            # Log error
            logger.error(
                f"[{request_id}] {request.method} {request.url.path} - "
                f"ERROR: {str(e)} - {process_time:.4f}s"
            )

            # Return error response
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal Server Error",
                    "request_id": request_id,
                    "timestamp": datetime.now().isoformat(),
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-Process-Time": str(round(process_time, 4)),
                },
            )


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware"""

    def __init__(self, app: ASGIApp, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.calls = calls
        self.period = period
        self.clients = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get client IP
        client_ip = self._get_client_ip(request)
        current_time = time.time()

        # Clean old entries
        self._clean_old_entries(current_time)

        # Check rate limit
        if client_ip not in self.clients:
            self.clients[client_ip] = []

        client_requests = self.clients[client_ip]

        # Count requests in current period
        recent_requests = [
            req_time
            for req_time in client_requests
            if current_time - req_time < self.period
        ]

        if len(recent_requests) >= self.calls:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "limit": self.calls,
                    "period": self.period,
                    "retry_after": self.period,
                },
                headers={
                    "X-Rate-Limit": str(self.calls),
                    "X-Rate-Limit-Period": str(self.period),
                    "X-Rate-Limit-Remaining": "0",
                    "Retry-After": str(self.period),
                },
            )

        # Add current request time
        client_requests.append(current_time)
        self.clients[client_ip] = client_requests

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        remaining = max(0, self.calls - len(recent_requests) - 1)
        response.headers["X-Rate-Limit"] = str(self.calls)
        response.headers["X-Rate-Limit-Period"] = str(self.period)
        response.headers["X-Rate-Limit-Remaining"] = str(remaining)

        return response

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        return request.client.host if request.client else "unknown"

    def _clean_old_entries(self, current_time: float):
        """Clean old rate limit entries"""
        for client_ip in list(self.clients.keys()):
            self.clients[client_ip] = [
                req_time
                for req_time in self.clients[client_ip]
                if current_time - req_time < self.period
            ]
            if not self.clients[client_ip]:
                del self.clients[client_ip]


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )

        return response


class CacheControlMiddleware(BaseHTTPMiddleware):
    """Add cache control headers"""

    def __init__(self, app: ASGIApp, cache_control: str = "no-cache"):
        super().__init__(app)
        self.cache_control = cache_control

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Add cache control headers
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        elif request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "public, max-age=31536000"  # 1 year
        else:
            response.headers["Cache-Control"] = self.cache_control

        return response


class CORSMiddleware(BaseHTTPMiddleware):
    """Enhanced CORS middleware with more control"""

    def __init__(
        self,
        app: ASGIApp,
        allow_origins: list = ["*"],
        allow_methods: list = ["*"],
        allow_headers: list = ["*"],
        expose_headers: list = ["X-Request-ID", "X-Process-Time"],
    ):
        super().__init__(app)
        self.allow_origins = allow_origins
        self.allow_methods = allow_methods
        self.allow_headers = allow_headers
        self.expose_headers = expose_headers

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        origin = request.headers.get("Origin")

        # Handle preflight requests
        if request.method == "OPTIONS":
            response = Response()
            response.headers["Access-Control-Allow-Origin"] = origin or "*"
            response.headers["Access-Control-Allow-Methods"] = ", ".join(
                self.allow_methods
            )
            response.headers["Access-Control-Allow-Headers"] = ", ".join(
                self.allow_headers
            )
            response.headers["Access-Control-Max-Age"] = "86400"
            return response

        # Process request
        response = await call_next(request)

        # Add CORS headers
        response.headers["Access-Control-Allow-Origin"] = origin or "*"
        response.headers["Access-Control-Expose-Headers"] = ", ".join(
            self.expose_headers
        )
        response.headers["Access-Control-Allow-Credentials"] = "true"

        return response


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Global error handling middleware"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except Exception as e:
            logger.exception(f"Unhandled exception: {str(e)}")

            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal Server Error",
                    "message": "An unexpected error occurred",
                    "timestamp": datetime.now().isoformat(),
                    "path": request.url.path,
                },
            )


class DatabaseConnectionMiddleware(BaseHTTPMiddleware):
    """Middleware to ensure database connections are available"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Add database health check for API endpoints
        if request.url.path.startswith("/api/"):
            try:
                # This would check database connectivity
                # For now, we'll just pass through
                pass
            except Exception as e:
                logger.error(f"Database connection error: {e}")
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": "Service Unavailable",
                        "message": "Database connection failed",
                        "timestamp": datetime.now().isoformat(),
                    },
                )

        return await call_next(request)
