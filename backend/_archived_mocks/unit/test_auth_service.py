# ABOUTME: Unit tests for AuthService with comprehensive authentication flow testing
# ABOUTME: Tests login, registration, JWT validation, rate limiting, and error handling

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

import pytest

from src.database.connection import AuthenticatedUser
from src.schemas.errors import AuthenticationError, RateLimitError
from src.schemas.responses import AuthResponse
from src.services.auth_service import AuthService, RateLimiter


class TestAuthService:
    """Unit tests for authentication service"""

    @pytest.fixture
    def auth_service(self):
        """Create AuthService instance for testing"""
        return AuthService()

    @pytest.fixture
    def mock_supabase_client(self):
        """Mock Supabase client"""
        with patch("src.services.auth_service.supabase_client") as mock:
            yield mock

    @pytest.fixture
    def sample_user_data(self):
        """Sample user data for testing"""
        return {
            "id": str(uuid4()),
            "email": "test@example.com",
            "user_metadata": {"name": "Test Student", "institution_id": str(uuid4())},
        }

    @pytest.fixture
    def sample_session_data(self):
        """Sample session data from Supabase"""
        return {
            "access_token": "sample-jwt",
            "refresh_token": "sample-rt",
            "expires_at": int((datetime.utcnow() + timedelta(hours=1)).timestamp()),
            "user": {"id": str(uuid4()), "email": "test@example.com"},
        }

    @pytest.mark.asyncio
    async def test_login_success(
        self, auth_service, mock_supabase_client, sample_session_data, sample_user_data
    ):
        """Test successful user login"""
        # Mock Supabase responses
        mock_supabase_client.auth.sign_in_with_password.return_value = AsyncMock(
            data=Mock(session=sample_session_data, user=sample_user_data)
        )

        with patch.object(
            auth_service, "_get_user_permissions", return_value=["read:cases"]
        ):
            result = await auth_service.login(
                "test@example.com", "password123", "127.0.0.1"
            )

        assert isinstance(result, AuthResponse)
        assert result.token == sample_session_data["access_token"]
        assert result.refresh_token == sample_session_data["refresh_token"]
        assert result.user["email"] == sample_user_data["email"]

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self, auth_service, mock_supabase_auth):
        """Test login with invalid credentials"""
        # Mock authentication failure
        mock_supabase_auth.sign_in_with_password.side_effect = Exception(
            "Invalid credentials"
        )

        with pytest.raises(AuthenticationError) as exc_info:
            await auth_service.login(
                "test@example.com", "wrong-pw", "127.0.0.1"
            )

        assert "login_failed" in exc_info.value.error_code

    @pytest.mark.asyncio
    async def test_login_rate_limiting(self, auth_service):
        """Test rate limiting on login attempts"""
        email = "test@example.com"
        ip = "127.0.0.1"

        # Simulate multiple failed attempts
        with patch.object(
            auth_service.rate_limiter, "is_rate_limited", return_value=True
        ):
            with pytest.raises(RateLimitError):
                await auth_service.login(email, "password", ip)

    @pytest.mark.asyncio
    async def test_register_success(
        self, auth_service, mock_supabase_auth, sample_session_data, sample_user_data
    ):
        """Test successful user registration"""
        mock_supabase_auth.sign_up.return_value = AsyncMock(
            data=Mock(session=sample_session_data, user=sample_user_data)
        )

        with patch.object(
            auth_service, "_get_user_permissions", return_value=["read:cases"]
        ):
            result = await auth_service.register(
                "newuser@example.com",
                "SecurePw123",
                "New Student",
                UUID("12345678-1234-5678-1234-567812345678"),
                "127.0.0.1",
            )

        assert isinstance(result, AuthResponse)
        assert result.user["email"] == "newuser@example.com"

    @pytest.mark.asyncio
    async def test_register_existing_email(self, auth_service, mock_supabase_auth):
        """Test registration with existing email"""
        mock_supabase_auth.sign_up.side_effect = Exception("User already registered")

        with pytest.raises(AuthenticationError):
            await auth_service.register(
                "existing@example.com",
                "password123",
                "Test User",
                UUID("12345678-1234-5678-1234-567812345678"),
                "127.0.0.1",
            )

    @pytest.mark.asyncio
    async def test_refresh_token_success(
        self, auth_service, mock_supabase_auth, sample_session_data
    ):
        """Test successful token refresh"""
        mock_supabase_auth.refresh_session.return_value = AsyncMock(
            data=Mock(session=sample_session_data)
        )

        with patch.object(
            auth_service, "_get_user_permissions", return_value=["read:cases"]
        ):
            result = await auth_service.refresh_token("valid_rtok")

        assert isinstance(result, AuthResponse)
        assert result.token == sample_session_data["access_token"]

    @pytest.mark.asyncio
    async def test_refresh_token_invalid(self, auth_service, mock_supabase_auth):
        """Test token refresh with invalid refresh token"""
        mock_supabase_auth.refresh_session.side_effect = Exception(
            "Invalid refresh token"
        )

        with pytest.raises(AuthenticationError):
            await auth_service.refresh_token("invalid-rt")

    @pytest.mark.asyncio
    async def test_validate_jwt_success(
        self, auth_service, mock_supabase_auth, sample_user_data
    ):
        """Test successful JWT validation"""
        mock_supabase_auth.get_user.return_value = AsyncMock(
            data=Mock(user=sample_user_data)
        )

        with patch.object(
            auth_service, "_get_user_permissions", return_value=["read:cases"]
        ):
            result = await auth_service.validate_jwt("valid_jwt_token")

        assert isinstance(result, AuthenticatedUser)
        assert result.email == sample_user_data["email"]

    @pytest.mark.asyncio
    async def test_validate_jwt_invalid(self, auth_service, mock_supabase_auth):
        """Test JWT validation with invalid token"""
        mock_supabase_auth.get_user.side_effect = Exception("Invalid JWT")

        with pytest.raises(AuthenticationError):
            await auth_service.validate_jwt("invalid_jwt_token")

    @pytest.mark.asyncio
    async def test_logout_success(self, auth_service, mock_supabase_auth):
        """Test successful logout"""
        mock_supabase_auth.sign_out.return_value = AsyncMock()

        result = await auth_service.logout("valid_jwt_token")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_user_permissions(self, auth_service):
        """Test getting user permissions"""
        with patch("src.services.auth_service.get_authenticated_db") as mock_db:
            mock_db.return_value.table.return_value.select.return_value.eq.return_value.execute.return_value = Mock(
                data=[{"permissions": ["read:cases", "create:sessions"]}]
            )

            permissions = await auth_service.get_user_permissions("user123")
            assert "read:cases" in permissions
            assert "create:sessions" in permissions


class TestRateLimiter:
    """Unit tests for rate limiting functionality"""

    @pytest.fixture
    def rate_limiter(self):
        """Create RateLimiter instance for testing"""
        return RateLimiter(max_attempts=3, window_minutes=5)

    def test_rate_limiter_allows_initial_attempts(self, rate_limiter):
        """Test rate limiter allows initial attempts"""
        key = "test_key"

        assert not rate_limiter.is_rate_limited(key)
        rate_limiter.record_attempt(key, failed=True)

        assert not rate_limiter.is_rate_limited(key)

    def test_rate_limiter_blocks_after_max_attempts(self, rate_limiter):
        """Test rate limiter blocks after max attempts"""
        key = "test_key"

        # Record max attempts
        for _ in range(3):
            rate_limiter.record_attempt(key, failed=True)

        assert rate_limiter.is_rate_limited(key)

    def test_rate_limiter_successful_attempt_resets(self, rate_limiter):
        """Test successful attempt resets rate limiting"""
        key = "test_key"

        # Record failed attempts
        rate_limiter.record_attempt(key, failed=True)
        rate_limiter.record_attempt(key, failed=True)

        # Successful attempt should reset
        rate_limiter.record_attempt(key, failed=False)

        assert not rate_limiter.is_rate_limited(key)

    def test_rate_limiter_cleanup_old_attempts(self, rate_limiter):
        """Test rate limiter cleans up old attempts"""
        key = "test_key"

        # Manually add old attempts
        old_time = datetime.utcnow() - timedelta(minutes=10)
        rate_limiter.attempts[key] = [old_time] * 5

        # Should not be rate limited due to old attempts
        assert not rate_limiter.is_rate_limited(key)
