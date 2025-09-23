# middleware.py - Custom middleware for request tracking and logging
import uuid
import time
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
import json

logger = logging.getLogger(__name__)

class RequestTrackingMiddleware(BaseHTTPMiddleware):
    """Middleware to track requests with unique IDs and timing."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate unique request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Start timing
        start_time = time.time()

        # Extract user info from request
        user_id = None
        if hasattr(request, 'path_params') and 'user_id' in request.path_params:
            user_id = request.path_params['user_id']

        # Extract ticker info
        ticker = None
        if hasattr(request, 'path_params') and 'ticker' in request.path_params:
            ticker = request.path_params['ticker']

        # Log request start
        logger.info(
            json.dumps({
                "event": "request_start",
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "user_id": user_id,
                "ticker": ticker,
                "timestamp": time.time()
            })
        )

        # Process request
        try:
            response = await call_next(request)

            # Calculate processing time
            process_time = time.time() - start_time

            # Log request completion
            logger.info(
                json.dumps({
                    "event": "request_complete",
                    "request_id": request_id,
                    "method": request.method,
                    "path": str(request.url.path),
                    "status_code": response.status_code,
                    "user_id": user_id,
                    "ticker": ticker,
                    "process_time_ms": round(process_time * 1000, 2),
                    "timestamp": time.time()
                })
            )

            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id

            return response

        except Exception as e:
            # Calculate processing time even for errors
            process_time = time.time() - start_time

            # Log request error
            logger.error(
                json.dumps({
                    "event": "request_error",
                    "request_id": request_id,
                    "method": request.method,
                    "path": str(request.url.path),
                    "user_id": user_id,
                    "ticker": ticker,
                    "error": str(e),
                    "process_time_ms": round(process_time * 1000, 2),
                    "timestamp": time.time()
                })
            )

            raise

class TimeoutMiddleware(BaseHTTPMiddleware):
    """Middleware to handle request timeouts."""

    def __init__(self, app, timeout_seconds: int = 30):
        super().__init__(app)
        self.timeout_seconds = timeout_seconds

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        import asyncio

        try:
            # Create a timeout task
            response = await asyncio.wait_for(
                call_next(request),
                timeout=self.timeout_seconds
            )
            return response

        except asyncio.TimeoutError:
            request_id = getattr(request.state, 'request_id', None)
            logger.error(
                json.dumps({
                    "event": "request_timeout",
                    "request_id": request_id,
                    "method": request.method,
                    "path": str(request.url.path),
                    "timeout_seconds": self.timeout_seconds,
                    "timestamp": time.time()
                })
            )

            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=504,
                content={
                    "error": {
                        "type": "TimeoutError",
                        "message": f"Request timed out after {self.timeout_seconds} seconds",
                        "timestamp": time.time()
                    }
                }
            )

def setup_cors_middleware(app, cors_origins: list = None):
    """Setup CORS middleware with proper configuration."""
    if cors_origins is None:
        cors_origins = ["*"]  # Default to allow all origins

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*", "X-Request-ID"],
        expose_headers=["X-Request-ID"]
    )

def setup_security_middleware(app, trusted_hosts: list = None):
    """Setup security middleware."""
    if trusted_hosts is None:
        trusted_hosts = ["*"]  # Default to allow all hosts

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=trusted_hosts
    )

def setup_custom_middleware(app, timeout_seconds: int = 30):
    """Setup custom middleware stack."""
    # Add request tracking
    app.add_middleware(RequestTrackingMiddleware)

    # Add timeout handling
    app.add_middleware(TimeoutMiddleware, timeout_seconds=timeout_seconds)
