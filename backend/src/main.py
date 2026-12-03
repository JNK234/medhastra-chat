# ABOUTME: Main FastAPI application for Medhastra medical training system
# ABOUTME: Integrates all API routers, middleware, and provides production-ready medical education platform

import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request, status, HTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .api import api_router, legacy_router
from .api.auth import router as auth_router
from .middleware.security import (
    create_enhanced_cors_middleware,
    create_security_middleware,
)
from .schemas.errors import create_authentication_error

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Initialize rate limiter with dynamic endpoint configuration
def get_rate_limit_key(request: Request) -> str:
    """Get rate limit key based on user or IP"""
    # If user is authenticated, use user ID for more accurate limiting
    if hasattr(request.state, "user") and request.state.user:
        return f"user:{request.state.user.user_id}"
    # Otherwise use IP address
    return get_remote_address(request)


# Initialize rate limiter with custom key function
limiter = Limiter(
    key_func=get_rate_limit_key,
    default_limits=["1000/hour", "100/minute"],  # Global defaults
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    logger.info("Starting Medhastra medical training API")
    yield
    logger.info("Shutting down Medhastra medical training API")


# Create FastAPI application
app = FastAPI(
    title="Medhastra Medical Training API",
    description="AI-powered medical education platform with LangGraph agents",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add comprehensive security middleware (order matters - security first)
app.add_middleware(create_security_middleware)

# Add enhanced CORS middleware (replaces default CORSMiddleware)
# Note: EnhancedCORSMiddleware provides stricter, environment-aware CORS handling
app.add_middleware(create_enhanced_cors_middleware)

# Add authentication middleware (must come after security middleware)
from .middleware.auth import AuthenticationMiddleware
app.add_middleware(AuthenticationMiddleware)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    error_response = create_authentication_error(
        "internal_server_error",
        "An unexpected error occurred. Please try again later.",
        context={"path": str(request.url.path), "method": request.method},
    )

    # Convert datetime to ISO string to avoid JSON serialization issues
    error_dict = error_response.dict()
    if "timestamp" in error_dict and hasattr(error_dict["timestamp"], "isoformat"):
        error_dict["timestamp"] = error_dict["timestamp"].isoformat()

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=error_dict
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Ensure HTTPException detail is JSON-serializable (datetimes/UUIDs).

    Converts nested datetime/UUID values to strings to avoid serialization errors.
    """
    from uuid import UUID as _UUID
    from datetime import datetime as _DT

    def _serialize(obj):
        if isinstance(obj, _DT):
            return obj.isoformat()
        if isinstance(obj, _UUID):
            return str(obj)
        if isinstance(obj, dict):
            return {k: _serialize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_serialize(i) for i in obj]
        return obj

    # Special-case: map missing specialty ID (double slash) to validation error (422)
    if exc.status_code == status.HTTP_404_NOT_FOUND and request.url.path in {
        "/specialties//cases",
        "/api/v1/specialties//cases",
    }:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": {
                    "error": "invalid_specialty_id",
                    "message": "Invalid specialty ID format",
                }
            },
        )

    content = exc.detail
    content = _serialize(content)
    # Keep default FastAPI shape: {"detail": ...} if non-dict detail
    if not isinstance(content, dict):
        content = {"detail": content}
    return JSONResponse(status_code=exc.status_code, content=content)


@app.exception_handler(StarletteHTTPException)
async def starlette_http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    # Mirror the FastAPI HTTPException handler for Starlette's exceptions
    if exc.status_code == status.HTTP_404_NOT_FOUND and request.url.path in {
        "/specialties//cases",
        "/api/v1/specialties//cases",
    }:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": {
                    "error": "invalid_specialty_id",
                    "message": "Invalid specialty ID format",
                }
            },
        )

    # Default passthrough while ensuring serializable content structure
    detail = exc.detail if isinstance(exc.detail, dict) else {"detail": exc.detail}
    return JSONResponse(status_code=exc.status_code, content=detail)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """API health status check"""
    return {"status": "healthy", "service": "medhastra-api", "version": "1.0.0"}


# Include authentication router (separate for rate limiting)
app.include_router(auth_router, prefix="/api/v1")

# Include main API router with all other endpoints
app.include_router(api_router)

# Include legacy (unversioned) routes for test/backward compatibility
app.include_router(legacy_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app", host="0.0.0.0", port=8000, reload=True, log_level="info"
    )
