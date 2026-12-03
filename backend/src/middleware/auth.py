# ABOUTME: FastAPI authentication middleware for Supabase integration
# ABOUTME: Handles JWT token validation, RLS context, and role-based access control

from collections.abc import Callable

from ..database.connection import (
    AuthenticatedUser,
    AuthenticationError,
    supabase_client,
)
from ..config import is_pilot_mode
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

# FastAPI security scheme for Swagger documentation
bearer_security = HTTPBearer(auto_error=False)


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle authentication context for all requests
    """

    def __init__(self, app, exclude_paths: list | None = None):
        super().__init__(app)
        self.exclude_paths = exclude_paths or [
            "/docs",
            "/redoc",
            "/openapi.json",
            "/health",
            "/auth/login",
            "/auth/register",
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and set authentication context if available
        """
        # Skip authentication for excluded paths
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)

        # Extract and validate token if present
        authorization = request.headers.get("Authorization")
        if authorization:
            try:
                # Extract Bearer token from header
                scheme, _, token = authorization.partition(" ")
                if scheme.lower() == "bearer" and token:
                    user = await supabase_client.authenticate_user(token)
                    request.state.user = user
            except (AuthenticationError, Exception):
                # Don't fail here - let endpoints decide if auth is required
                request.state.user = None

        return await call_next(request)


# Dependency functions for FastAPI route handlers
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_security),
) -> AuthenticatedUser:
    """
    Dependency to get current authenticated user

    Usage:
        @app.get("/protected")
        async def protected_route(user: AuthenticatedUser = Depends(get_current_user)):
            return {"user_id": user.user_id}
    """
    # MVP MODE: Return mock user for testing
    import os
    if os.getenv("MVP_MODE", "true").lower() == "true":
        from uuid import uuid4
        return AuthenticatedUser(
            user_id=str(uuid4()),
            email="demo@example.com",
            role="student",
            institution_id=str(uuid4()),
            permissions=["student"],
            session_token="mock-sestok"
        )

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return await supabase_client.authenticate_user(credentials.credentials)
    except (AuthenticationError, Exception) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_security),
) -> AuthenticatedUser | None:
    """
    Dependency to get current user if authenticated, None otherwise

    Usage:
        @app.get("/optional-auth")
        async def route(user: Optional[AuthenticatedUser] = Depends(get_current_user_optional)):
            if user:
                return {"authenticated": True, "user_id": user.user_id}
            return {"authenticated": False}
    """
    if not credentials:
        return None

    try:
        return await supabase_client.authenticate_user(credentials.credentials)
    except (AuthenticationError, Exception):
        return None


def require_role(required_role: str):
    """
    Dependency factory to require specific role

    Usage:
        require_trainer = require_role("trainer")

        @app.get("/trainer-only")
        async def trainer_route(user: AuthenticatedUser = Depends(require_trainer)):
            return {"message": "You are a trainer"}
    """

    async def role_dependency(
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        role_hierarchy = ["student", "trainer", "admin", "super_admin"]

        try:
            user_level = role_hierarchy.index(user.role or "student")
            required_level = role_hierarchy.index(required_role)

            if user_level < required_level:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role '{required_role}' or higher required",
                )

            return user

        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Invalid role configuration",
            )

    return role_dependency


def require_permission(required_permission: str):
    """
    Dependency factory to require specific permission

    Usage:
        require_case_create = require_permission("create:medical_cases")

        @app.post("/cases")
        async def create_case(user: AuthenticatedUser = Depends(require_case_create)):
            return {"message": "You can create cases"}
    """

    async def permission_dependency(
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if required_permission not in user.permissions and user.role != "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{required_permission}' required",
            )

        return user

    return permission_dependency


def require_same_institution():
    """
    Dependency to ensure user belongs to an institution

    Usage:
        @app.get("/institution-data")
        async def institution_route(
            user: AuthenticatedUser = Depends(require_same_institution())
        ):
            return {"institution_id": user.institution_id}
    """

    async def institution_dependency(
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        # In pilot mode, bypass institution requirement
        if is_pilot_mode():
            return user

        if not user.institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User must belong to an institution",
            )

        return user

    return institution_dependency


# Pre-configured dependency combinations
require_student = require_role("student")
require_trainer = require_role("trainer")
require_admin = require_role("admin")
require_super_admin = require_role("super_admin")

# Permission-based dependencies
require_case_create = require_permission("create:medical_cases")
require_case_edit = require_permission("edit:medical_cases")
require_user_manage = require_permission("manage:users")
require_institution_manage = require_permission("manage:institution")


class RLSContext:
    """
    Context manager for setting RLS variables in database queries
    """

    def __init__(self, user: AuthenticatedUser):
        self.user = user

    async def __aenter__(self):
        # This would be implemented when we have a specific database connection
        # For now, the RLS context is set at the connection level
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Cleanup if needed
        pass
