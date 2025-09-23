# exceptions.py - Custom exceptions and error handling
from typing import Any, Dict, Optional
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging
import traceback
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class NotFoundError(Exception):
    """Raised when a resource is not found."""
    def __init__(self, message: str, resource_type: str = "Resource"):
        self.message = message
        self.resource_type = resource_type
        super().__init__(self.message)

class ValidationError(Exception):
    """Raised when validation fails."""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)

class ProviderError(Exception):
    """Raised when external provider fails."""
    def __init__(self, message: str, provider: str = "Unknown"):
        self.message = message
        self.provider = provider
        super().__init__(self.message)

class RateLimitError(Exception):
    """Raised when rate limit is exceeded."""
    def __init__(self, message: str, retry_after: Optional[int] = None):
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)

def create_error_response(
    status_code: int,
    message: str,
    error_type: str = "Error",
    details: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None
) -> JSONResponse:
    """Create standardized error response."""
    
    error_body = {
        "error": {
            "type": error_type,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status_code": status_code
        }
    }
    
    if details:
        error_body["error"]["details"] = details
    
    if request_id:
        error_body["request_id"] = request_id
    
    return JSONResponse(
        status_code=status_code,
        content=error_body
    )

async def not_found_exception_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    """Handle NotFoundError exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Resource not found: {exc.message} (Request ID: {request_id})")
    
    return create_error_response(
        status_code=404,
        message=exc.message,
        error_type="NotFoundError",
        request_id=request_id
    )

async def validation_exception_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle ValidationError exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Validation error: {exc.message} (Request ID: {request_id})")
    
    details = {}
    if exc.field:
        details["field"] = exc.field
    
    return create_error_response(
        status_code=400,
        message=exc.message,
        error_type="ValidationError",
        details=details,
        request_id=request_id
    )

async def provider_error_handler(request: Request, exc: ProviderError) -> JSONResponse:
    """Handle ProviderError exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.error(f"Provider error ({exc.provider}): {exc.message} (Request ID: {request_id})")
    
    return create_error_response(
        status_code=502,
        message=f"External provider error: {exc.message}",
        error_type="ProviderError",
        details={"provider": exc.provider},
        request_id=request_id
    )

async def rate_limit_handler(request: Request, exc: RateLimitError) -> JSONResponse:
    """Handle RateLimitError exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Rate limit exceeded: {exc.message} (Request ID: {request_id})")
    
    details = {}
    if exc.retry_after:
        details["retry_after_seconds"] = exc.retry_after
    
    response = create_error_response(
        status_code=429,
        message=exc.message,
        error_type="RateLimitError",
        details=details,
        request_id=request_id
    )
    
    # Add Retry-After header if specified
    if exc.retry_after:
        response.headers["Retry-After"] = str(exc.retry_after)
    
    return response

async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle ValueError exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Value error: {str(exc)} (Request ID: {request_id})")
    
    return create_error_response(
        status_code=400,
        message=str(exc),
        error_type="ValueError",
        request_id=request_id
    )

async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle generic exceptions."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.error(f"Unhandled exception: {str(exc)} (Request ID: {request_id})")
    logger.error(f"Traceback: {traceback.format_exc()}")
    
    return create_error_response(
        status_code=500,
        message="Internal server error",
        error_type="InternalError",
        request_id=request_id
    )

async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle FastAPI validation errors."""
    request_id = getattr(request.state, 'request_id', None)
    
    logger.warning(f"Request validation error: {exc.errors()} (Request ID: {request_id})")
    
    # Extract validation errors
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })
    
    return create_error_response(
        status_code=422,
        message="Request validation failed",
        error_type="ValidationError",
        details={"validation_errors": errors},
        request_id=request_id
    )
