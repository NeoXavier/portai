from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from datetime import datetime, timezone
import os
import logging
from dotenv import load_dotenv

from .api.routes import router as main_router
from .api import users, health, recommend, fetch, chat
from ..core.exceptions import (
    NotFoundError, ValidationError, ProviderError, RateLimitError,
    not_found_exception_handler, validation_exception_handler,
    provider_error_handler, rate_limit_handler, value_error_handler,
    generic_exception_handler, validation_error_handler
)
from ..core.middleware import setup_cors_middleware, setup_security_middleware, setup_custom_middleware
from ..core.startup import run_startup_tasks

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S UTC'
)

# Get CORS origins from environment
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:8080,http://127.0.0.1:8080,http://localhost:3000,http://127.0.0.1:3000").split(",")
cors_origins = [origin.strip() for origin in cors_origins]

# Create FastAPI app
app = FastAPI(
    title="PortAI Backend",
    description="Financial Advisor Chatbot Backend API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# Setup middleware
setup_cors_middleware(app, cors_origins)
setup_security_middleware(app)
setup_custom_middleware(app, timeout_seconds=30)

# Add exception handlers
app.add_exception_handler(NotFoundError, not_found_exception_handler)
app.add_exception_handler(ValidationError, validation_exception_handler)
app.add_exception_handler(ProviderError, provider_error_handler)
app.add_exception_handler(RateLimitError, rate_limit_handler)
app.add_exception_handler(ValueError, value_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Health check models
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str
    environment: str

# Health check endpoint
@app.get("/healthz", response_model=HealthResponse)
async def health_check():
    #Health check endpoint for monitoring and deployment verification.
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
        version="1.0.0",
        environment=os.getenv("ENVIRONMENT", "development")
    )

# Include API v1 routers
app.include_router(main_router)
app.include_router(fetch.router)
app.include_router(recommend.router)
app.include_router(users.router)
app.include_router(health.router)
app.include_router(chat.router)

# Root redirect
@app.get("/")
async def root():
    #Root endpoint redirects to API v1.
    return JSONResponse(
        status_code=302,
        headers={"Location": "/api/"}
    )

# Startup event
@app.on_event("startup")
async def startup_event():
    """Run startup tasks when application starts."""
    logger = logging.getLogger(__name__)
    logger.info("Application startup initiated")
    # Run cache warming in background
    import threading
    thread = threading.Thread(target=run_startup_tasks)
    thread.daemon = True
    thread.start()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        port=8000,
        reload=True
    )

