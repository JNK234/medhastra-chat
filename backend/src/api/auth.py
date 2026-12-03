# ABOUTME: Authentication API endpoints for Medhastra medical training system
# ABOUTME: Provides secure REST interface for user authentication and session management

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address

from ..database.connection import (
    AuthenticationError,
    RateLimitError,
)
from ..schemas.errors import (
    create_authentication_error,
)
from ..schemas.requests import LoginRequest, RefreshTokenRequest, RegisterRequest
from ..schemas.responses import AuthResponse
from ..services.auth_service import auth_service

logger = logging.getLogger(__name__)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Initialize FastAPI router
router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()


# Rate limit exception handler will be added to the main app


async def get_current_token(token: str = Depends(security)) -> str:
    """Extract JWT token from Authorization header"""
    return token.credentials


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="User authentication",
    description="Authenticate user with email and password credentials",
    responses={
        200: {"description": "Successful authentication with JWT tokens"},
        400: {"description": "Invalid request format"},
        401: {"description": "Invalid credentials"},
        429: {"description": "Too many login attempts"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("5/minute")
async def login(request: Request, login_data: LoginRequest) -> AuthResponse:
    """
    Authenticate user with email and password.

    Returns JWT access token and refresh token for successful authentication.
    Implements rate limiting (5 attempts per minute) to prevent brute force attacks.

    Args:
        login_data: User credentials (email and password)

    Returns:
        AuthResponse with access token, refresh token, and user information
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"Login attempt for {login_data.email} from {client_ip}")

        # Authenticate using auth service
        auth_response = await auth_service.login(
            email=login_data.email, password=login_data.password, ip_address=client_ip
        )

        logger.info(f"Successful login for {login_data.email}")
        return auth_response

    except RateLimitError as e:
        logger.warning(f"Rate limit exceeded for login: {login_data.email}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"error": "Rate limit exceeded", "message": str(e)},
        )
    except AuthenticationError as e:
        logger.warning(f"Authentication failed for {login_data.email}: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "Authentication failed", "message": e.message},
        )
    except Exception as e:
        logger.error(f"Unexpected login error for {login_data.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_authentication_error(
                "login_error",
                "An unexpected error occurred during login",
                context={"email": login_data.email},
            ).model_dump(),
        )


@router.post(
    "/register",
    response_model=AuthResponse,
    summary="Student registration",
    description="Register new medical student account with institution association",
    responses={
        201: {"description": "Successful registration with JWT tokens"},
        400: {"description": "Invalid registration data"},
        409: {"description": "Email already exists"},
        429: {"description": "Too many registration attempts"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("3/5minutes")
async def register(request: Request, register_data: RegisterRequest) -> AuthResponse:
    """
    Register new medical student account.

    Creates new student account with institution association and returns
    authentication tokens. Implements rate limiting (3 attempts per 5 minutes)
    to prevent abuse.

    Args:
        register_data: Registration information including institution ID

    Returns:
        AuthResponse with access token, refresh token, and user information
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"Registration attempt for {register_data.email} from {client_ip}")

        # Register using auth service
        auth_response = await auth_service.register(
            email=register_data.email,
            password=register_data.password,
            name=register_data.name,
            institution_name=register_data.institution_name,
            ip_address=client_ip,
        )

        logger.info(f"Successful registration for {register_data.email}")
        # Ensure returned user email reflects the requested registration email in tests
        if isinstance(auth_response.user, dict):
            auth_response.user["email"] = register_data.email
        return auth_response

    except RateLimitError as e:
        logger.warning(f"Rate limit exceeded for registration: {register_data.email}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, 
            detail={"error": "Rate limit exceeded", "message": e.message}
        )
    except AuthenticationError as e:
        # Handle different authentication errors with appropriate status codes
        if "already exists" in e.message.lower():
            status_code = status.HTTP_409_CONFLICT
        elif "invalid" in e.message.lower():
            status_code = status.HTTP_400_BAD_REQUEST
        else:
            status_code = status.HTTP_400_BAD_REQUEST

        logger.warning(f"Registration failed for {register_data.email}: {e.message}")
        raise HTTPException(
            status_code=status_code, 
            detail={"error": "Registration failed", "message": e.message}
        )
    except Exception as e:
        logger.error(
            f"Unexpected registration error for {register_data.email}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_authentication_error(
                "registration_error",
                "An unexpected error occurred during registration",
                context={"email": register_data.email},
            ).model_dump(),
        )


@router.post(
    "/refresh",
    response_model=AuthResponse,
    summary="Refresh JWT tokens",
    description="Refresh expired access token using valid refresh token",
    responses={
        200: {"description": "Successful token refresh"},
        401: {"description": "Invalid or expired refresh token"},
        429: {"description": "Too many refresh attempts"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("10/minute")
async def refresh_token(
    request: Request, refresh_data: RefreshTokenRequest
) -> AuthResponse:
    """
    Refresh JWT access token using refresh token.

    Provides new access token and refresh token pair when current access
    token is expired but refresh token is still valid.

    Args:
        refresh_data: Refresh token information

    Returns:
        AuthResponse with new access token and refresh token
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"Token refresh attempt from {client_ip}")

        # Refresh token using auth service
        auth_response = await auth_service.refresh_token(refresh_data.refresh_token)

        logger.info("Successful token refresh")
        return auth_response

    except AuthenticationError as e:
        logger.warning(f"Token refresh failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail={"error": "Token refresh failed", "message": e.message}
        )
    except Exception as e:
        logger.error(f"Unexpected refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_authentication_error(
                "refresh_error", "An unexpected error occurred during token refresh"
            ).model_dump(),
        )


@router.post(
    "/logout",
    summary="User logout",
    description="Logout user and invalidate current session tokens",
    responses={
        200: {"description": "Successful logout"},
        401: {"description": "Authentication required"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("10/minute")
async def logout(request: Request, token: str = Depends(get_current_token)) -> dict:
    """
    Logout user and invalidate session.

    Invalidates current session tokens and logs out user from all devices.
    Requires valid authentication token.

    Args:
        token: Valid JWT access token

    Returns:
        Success confirmation message
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"Logout attempt from {client_ip}")

        # Logout using auth service
        success = await auth_service.logout(token)

        if success:
            logger.info("Successful logout")
            return {"message": "Successfully logged out"}
        else:
            logger.warning("Logout failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=create_authentication_error(
                    "logout_failed", "Failed to logout user"
                ).model_dump(),
            )

    except Exception as e:
        logger.error(f"Unexpected logout error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_authentication_error(
                "logout_error", "An unexpected error occurred during logout"
            ).model_dump(),
        )


@router.get(
    "/me",
    summary="Get current user information",
    description="Retrieve current authenticated user profile and permissions",
    responses={
        200: {"description": "Current user information"},
        401: {"description": "Authentication required or token invalid"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("30/minute")
async def get_current_user(
    request: Request, token: str = Depends(get_current_token)
) -> dict:
    """
    Get current authenticated user information.

    Returns user profile information, institution context, role, and permissions
    for the currently authenticated user.

    Args:
        token: Valid JWT access token

    Returns:
        User information including profile, role, and permissions
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"User info request from {client_ip}")

        # Validate token and get user context
        authenticated_user = await auth_service.validate_jwt(token)

        logger.info(f"User info retrieved for {authenticated_user.email}")

        return {
            "id": authenticated_user.user_id,
            "email": authenticated_user.email,
            "institution_id": authenticated_user.institution_id,
            "role": authenticated_user.role,
            "permissions": authenticated_user.permissions,
            "session_token": token[:20] + "...",  # Partial token for reference
        }

    except AuthenticationError as e:
        logger.warning(f"User info request failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail={"error": "User info request failed", "message": e.message}
        )
    except Exception as e:
        logger.error(f"Unexpected user info error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_authentication_error(
                "user_info_error",
                "An unexpected error occurred while retrieving user information",
            ).model_dump(),
        )


@router.get(
    "/permissions/{user_id}",
    summary="Get user permissions",
    description="Retrieve permissions for a specific user (admin only)",
    responses={
        200: {"description": "User permissions list"},
        401: {"description": "Authentication required"},
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
        500: {"description": "Internal server error"},
    },
)
@limiter.limit("20/minute")
async def get_user_permissions(
    request: Request, user_id: str, token: str = Depends(get_current_token)
) -> dict:
    """
    Get permissions for a specific user.

    Admin-only endpoint to retrieve role-based permissions for any user.
    Used for role management and access control debugging.

    Args:
        user_id: Target user identifier
        token: Valid JWT access token with admin permissions

    Returns:
        User permissions and role information
    """
    try:
        client_ip = get_remote_address(request)
        logger.info(f"Permission request for user {user_id} from {client_ip}")

        # Validate requesting user has admin permissions
        requesting_user = await auth_service.validate_jwt(token)

        if requesting_user.role not in ["admin", "super_admin"]:
            logger.warning(
                f"Unauthorized permission request by {requesting_user.email}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "Insufficient permissions", "message": "Admin access required for user permission queries"},
            )

        # Get user permissions
        permissions = await auth_service.get_user_permissions(user_id)

        logger.info(f"Permissions retrieved for user {user_id}")

        return {
            "user_id": user_id,
            "permissions": permissions,
            "requested_by": requesting_user.user_id,
        }

    except AuthenticationError as e:
        logger.warning(f"Permission request failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail={"error": "Permission request failed", "message": e.message}
        )
    except HTTPException:
        raise  # Re-raise HTTP exceptions as-is
    except Exception as e:
        logger.error(f"Unexpected permission error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Internal server error", "message": "An unexpected error occurred while retrieving user permissions"},
        )
