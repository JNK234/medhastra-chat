# ABOUTME: Authentication service for Medhastra medical training system
# ABOUTME: Provides secure authentication using Supabase Auth with multi-tenant support

import logging
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from ..database.connection import (
    AuthenticatedUser,
    AuthenticationError,
    RateLimitError,
    supabase_client,
)
from ..config import is_pilot_mode, DEFAULT_INSTITUTION_TYPE
from ..schemas.errors import (
    create_authentication_error,
    create_rate_limit_error,
    create_validation_error,
)
from ..schemas.responses import AuthResponse

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple in-memory rate limiter for authentication attempts"""

    def __init__(self):
        self._attempts: dict[str, list] = {}
        self._lockouts: dict[str, datetime] = {}

    def is_rate_limited(
        self, key: str, max_attempts: int = 5, window_minutes: int = 1
    ) -> bool:
        """Check if key is rate limited"""
        now = datetime.utcnow()

        # Check if currently locked out
        if key in self._lockouts:
            if now < self._lockouts[key]:
                return True
            else:
                del self._lockouts[key]

        # Clean old attempts
        if key in self._attempts:
            cutoff = now - timedelta(minutes=window_minutes)
            self._attempts[key] = [
                attempt for attempt in self._attempts[key] if attempt > cutoff
            ]

        # Check current attempts
        current_attempts = len(self._attempts.get(key, []))
        return current_attempts >= max_attempts

    def record_attempt(self, key: str, failed: bool = False, lockout_minutes: int = 15):
        """Record an authentication attempt"""
        now = datetime.utcnow()

        if key not in self._attempts:
            self._attempts[key] = []

        self._attempts[key].append(now)

        # If failed and over limit, apply lockout
        if failed and len(self._attempts[key]) >= 5:
            self._lockouts[key] = now + timedelta(minutes=lockout_minutes)
            logger.warning(f"Rate limit lockout applied for {key}")


class AuthService:
    """Authentication service using Supabase Auth with educational compliance"""

    def __init__(self):
        self.supabase = supabase_client
        self.rate_limiter = RateLimiter()

    async def login(
        self, email: str, password: str, ip_address: str = None
    ) -> AuthResponse:
        """
        Authenticate user with email and password

        Args:
            email: User email address
            password: User password
            ip_address: Client IP for rate limiting

        Returns:
            AuthResponse with tokens and user information

        Raises:
            RateLimitError: If too many failed attempts
            AuthenticationError: If credentials invalid
        """
        rate_key = ip_address or email

        # Check rate limiting
        if self.rate_limiter.is_rate_limited(rate_key):
            logger.warning(f"Rate limit exceeded for login attempt: {email}")
            raise RateLimitError(
                **create_rate_limit_error(
                    "login_attempts_exceeded",
                    "Too many login attempts. Please try again later.",
                    context={"email": email, "ip": ip_address},
                ).dict()
            )

        try:
            logger.info(f"Login attempt for user: {email}")

            # Use Supabase Auth for authentication
            auth_response = self.supabase.client.auth.sign_in_with_password(
                {"email": email, "password": password}
            )

            if not auth_response.user or not auth_response.session:
                self.rate_limiter.record_attempt(rate_key, failed=True)
                raise AuthenticationError(
                    **create_authentication_error(
                        "invalid_credentials",
                        "Invalid email or password",
                        context={"email": email},
                    ).dict()
                )

            user = auth_response.user
            session = auth_response.session

            # Get user permissions and institution context
            authenticated_user = await self._build_authenticated_user(
                user.id, user.email, session.access_token
            )

            # Record successful attempt
            self.rate_limiter.record_attempt(rate_key, failed=False)

            logger.info(
                f"Successful login for user: {email}, institution: {authenticated_user.institution_id}"
            )

            return AuthResponse(
                token=session.access_token,
                refresh_token=session.refresh_token,
                user={
                    "id": user.id,
                    "email": user.email,
                    "institution_id": authenticated_user.institution_id,
                    "role": authenticated_user.role,
                    "permissions": authenticated_user.permissions,
                },
                expires_at=datetime.fromtimestamp(session.expires_at)
                if isinstance(session.expires_at, int)
                else datetime.fromisoformat(session.expires_at.replace("Z", "+00:00")),
                permissions=authenticated_user.permissions,
            )

        except Exception as e:
            self.rate_limiter.record_attempt(rate_key, failed=True)
            logger.error(f"Login failed for {email}: {str(e)}")

            if isinstance(e, AuthenticationError | RateLimitError):
                raise

            raise AuthenticationError(
                **create_authentication_error(
                    "login_failed",
                    "Authentication failed. Please check your credentials.",
                    context={"email": email, "error": str(e)},
                ).dict()
            )

    async def register(
        self,
        email: str,
        password: str,
        name: str,
        institution_name: str = None,
        ip_address: str = None,
    ) -> AuthResponse:
        """
        Register new student account

        Args:
            email: Student email address
            password: Student password
            name: Student full name
            institution_name: Institution name (auto-creates if not exists)
            ip_address: Client IP for rate limiting

        Returns:
            AuthResponse with tokens and user information
        """
        rate_key = ip_address or email

        # Check rate limiting
        if self.rate_limiter.is_rate_limited(
            rate_key, max_attempts=3, window_minutes=5
        ):
            logger.warning(f"Rate limit exceeded for registration attempt: {email}")
            raise RateLimitError(
                **create_rate_limit_error(
                    "registration_attempts_exceeded",
                    "Too many registration attempts. Please try again later.",
                    context={"email": email, "ip": ip_address},
                ).dict()
            )

        try:
            logger.info(
                f"Registration attempt for user: {email}, institution: {institution_name}"
            )

            # In pilot mode, just store institution name without creating database entries
            # In non-pilot mode, this can be enhanced later to link to actual institutions

            # Use Supabase Auth for registration
            auth_response = self.supabase.client.auth.sign_up(
                {
                    "email": email,
                    "password": password,
                    "options": {
                        "data": {
                            "name": name,
                            "institution_name": institution_name,
                            "role": "student",
                        }
                    },
                }
            )

            if not auth_response.user:
                self.rate_limiter.record_attempt(rate_key, failed=True)
                raise AuthenticationError(
                    **create_authentication_error(
                        "registration_failed",
                        "Failed to create account. Please check your information.",
                        context={"email": email},
                    ).dict()
                )

            user = auth_response.user
            session = auth_response.session

            # In pilot mode, skip database profile creation for now
            # This can be enhanced later when moving to full institution mode

            # Build authenticated user context
            authenticated_user = await self._build_authenticated_user(
                user.id, email, session.access_token if session else None
            )

            self.rate_limiter.record_attempt(rate_key, failed=False)

            logger.info(f"Successful registration for user: {email}")

            return AuthResponse(
                token=session.access_token if session else "",
                refresh_token=session.refresh_token if session else "",
                user={
                    "id": user.id,
                    "email": email,
                    "institution_name": institution_name,
                    "role": "student",
                    "permissions": ["read:own_profile", "update:own_profile"],
                },
                expires_at=datetime.fromisoformat(
                    session.expires_at.replace("Z", "+00:00")
                )
                if session
                else datetime.utcnow(),
                permissions=authenticated_user.permissions,
            )

        except Exception as e:
            self.rate_limiter.record_attempt(rate_key, failed=True)
            logger.error(f"Registration failed for {email}: {str(e)}")

            if isinstance(e, AuthenticationError | RateLimitError):
                raise

            raise AuthenticationError(
                **create_authentication_error(
                    "registration_failed",
                    "Failed to create account. Please try again.",
                    context={"email": email, "error": str(e)},
                ).dict()
            )

    async def refresh_token(self, refresh_token: str) -> AuthResponse:
        """
        Refresh access token using refresh token

        Args:
            refresh_token: Valid refresh token

        Returns:
            AuthResponse with new tokens
        """
        try:
            logger.info("Token refresh attempt")

            auth_response = self.supabase.client.auth.refresh_session(refresh_token)

            if not auth_response.user or not auth_response.session:
                raise AuthenticationError(
                    **create_authentication_error(
                        "invalid-rt",
                        "Invalid or expired refresh token",
                        context={"refresh_token": refresh_token[:20] + "..."},
                    ).dict()
                )

            user = auth_response.user
            session = auth_response.session

            authenticated_user = await self._build_authenticated_user(
                user.id, user.email, session.access_token
            )

            logger.info(f"Successful token refresh for user: {user.email}")

            return AuthResponse(
                token=session.access_token,
                refresh_token=session.refresh_token,
                user={
                    "id": user.id,
                    "email": user.email,
                    "institution_id": authenticated_user.institution_id,
                    "role": authenticated_user.role,
                    "permissions": authenticated_user.permissions,
                },
                expires_at=datetime.fromtimestamp(session.expires_at)
                if isinstance(session.expires_at, int)
                else datetime.fromisoformat(session.expires_at.replace("Z", "+00:00")),
                permissions=authenticated_user.permissions,
            )

        except Exception as e:
            logger.error(f"Token refresh failed: {str(e)}")

            if isinstance(e, AuthenticationError):
                raise

            raise AuthenticationError(
                **create_authentication_error(
                    "refresh_failed",
                    "Failed to refresh token. Please login again.",
                    context={"error": str(e)},
                ).dict()
            )

    async def validate_jwt(self, token: str) -> AuthenticatedUser:
        """
        Validate JWT token and return authenticated user

        Args:
            token: JWT access token

        Returns:
            AuthenticatedUser with context information
        """
        try:
            user_response = self.supabase.client.auth.get_user(token)

            if not user_response.user:
                raise AuthenticationError(
                    **create_authentication_error(
                        "invalid_token",
                        "Invalid or expired token",
                        context={"token": token[:20] + "..."},
                    ).dict()
                )

            user = user_response.user

            return await self._build_authenticated_user(user.id, user.email, token)

        except Exception as e:
            logger.error(f"Token validation failed: {str(e)}")

            if isinstance(e, AuthenticationError):
                raise

            raise AuthenticationError(
                **create_authentication_error(
                    "validation_failed",
                    "Token validation failed",
                    context={"error": str(e)},
                ).dict()
            )

    async def get_user_permissions(self, user_id: str) -> list[str]:
        """
        Get user permissions based on role and institution

        Args:
            user_id: User identifier

        Returns:
            List of permission strings
        """
        try:
            # Query user role from database
            result = (
                self.supabase.service_client.from_("user_roles")
                .select("role_type, institution_id")
                .eq("user_id", user_id)
                .execute()
            )

            if not result.data:
                return ["read:own_profile"]  # Default permissions

            role = result.data[0]["role_type"]

            # Define role-based permissions
            permission_map = {
                "student": [
                    "read:own_profile",
                    "update:own_profile",
                    "read:cases",
                    "create:sessions",
                    "read:own_sessions",
                ],
                "trainer": [
                    "read:profiles",
                    "read:cases",
                    "read:sessions",
                    "create:feedback",
                    "read:reports",
                ],
                "admin": [
                    "read:all_profiles",
                    "update:all_profiles",
                    "manage:cases",
                    "manage:sessions",
                    "manage:institution",
                ],
                "super_admin": ["*"],
            }

            return permission_map.get(role, ["read:own_profile"])

        except Exception as e:
            logger.error(f"Failed to get permissions for user {user_id}: {str(e)}")
            return ["read:own_profile"]  # Fallback permissions

    async def logout(self, token: str) -> bool:
        """
        Logout user and invalidate session

        Args:
            token: JWT access token to invalidate

        Returns:
            True if successful
        """
        try:
            # Supabase sign_out is not async in the Python client, call it directly
            self.supabase.client.auth.sign_out()
            logger.info("User logged out successfully")
            return True
        except Exception as e:
            logger.error(f"Logout failed: {str(e)}")
            return False

    async def _build_authenticated_user(
        self, user_id: str, email: str, token: str
    ) -> AuthenticatedUser:
        """Build AuthenticatedUser object with context"""
        try:
            # Get user role and institution
            result = (
                self.supabase.service_client.from_("user_roles")
                .select("role_type, institution_id")
                .eq("user_id", user_id)
                .execute()
            )

            role = "student"
            institution_id = None

            if result.data:
                role = result.data[0]["role_type"]
                institution_id = result.data[0]["institution_id"]

            permissions = await self.get_user_permissions(user_id)

            return AuthenticatedUser(
                user_id=user_id,
                email=email,
                institution_id=institution_id,
                role=role,
                permissions=permissions,
                session_token=token,
            )

        except Exception as e:
            logger.error(f"Failed to build authenticated user: {str(e)}")
            # Return minimal authenticated user
            return AuthenticatedUser(
                user_id=user_id,
                email=email,
                institution_id=None,
                role="student",
                permissions=["read:own_profile"],
                session_token=token,
            )

    async def _verify_institution_exists(self, institution_id: UUID) -> bool:
        """Verify that institution exists"""
        result = (
            self.supabase.service_client.from_("institutions")
            .select("id")
            .eq("id", str(institution_id))
            .execute()
        )

        if not result.data:
            raise AuthenticationError(
                **create_validation_error(
                    "invalid_institution",
                    f"Institution {institution_id} does not exist",
                    context={"institution_id": str(institution_id)},
                ).dict()
            )

        return True

    async def _create_student_profile(
        self, user_id: str, email: str, name: str, institution_id: UUID
    ) -> bool:
        """Create student profile in database"""
        try:
            (
                self.supabase.service_client.from_("students")
                .insert(
                    {
                        "id": user_id,
                        "email": email,
                        "name": name,
                        "institution_id": str(institution_id),
                        "specialty_preferences": [],
                        "current_level": "beginner",
                        "created_at": datetime.utcnow().isoformat(),
                        "updated_at": datetime.utcnow().isoformat(),
                    }
                )
                .execute()
            )

            # Create user role entry
            (
                self.supabase.service_client.from_("user_roles")
                .insert(
                    {
                        "user_id": user_id,
                        "role_type": "student",
                        "institution_id": str(institution_id),
                        "created_at": datetime.utcnow().isoformat(),
                    }
                )
                .execute()
            )

            return True

        except Exception as e:
            logger.error(f"Failed to create student profile: {str(e)}")
            raise


# Global auth service instance
auth_service = AuthService()
