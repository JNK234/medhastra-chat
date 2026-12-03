# ABOUTME: Simple unit tests for authentication components without complex mocking
# ABOUTME: Tests basic functionality of auth classes and error creation

from uuid import uuid4

import pytest

from src.database.connection import AuthenticatedUser
from src.schemas.errors import (
    AuthenticationError,
    RateLimitError,
    create_authentication_error,
    create_rate_limit_error,
    create_validation_error,
)
from src.services.auth_service import RateLimiter


class TestRateLimiter:
    """Test rate limiting functionality"""

    @pytest.fixture
    def rate_limiter(self):
        """Create a rate limiter for testing"""
        return RateLimiter()

    def test_rate_limiter_initialization(self, rate_limiter):
        """Test rate limiter initializes correctly"""
        assert rate_limiter._attempts == {}
        assert rate_limiter._lockouts == {}

    def test_no_initial_rate_limiting(self, rate_limiter):
        """Test that new keys are not rate limited"""
        assert not rate_limiter.is_rate_limited("test_key")

    def test_failed_attempts_tracking(self, rate_limiter):
        """Test that failed attempts are tracked"""
        key = "test_key"
        rate_limiter.record_attempt(key, failed=True)

        # Should have one failed attempt
        assert len(rate_limiter._attempts.get(key, [])) == 1

    def test_successful_attempts_reset_counter(self, rate_limiter):
        """Test that successful attempts reset the counter"""
        key = "test_key"

        # Record some failed attempts
        rate_limiter.record_attempt(key, failed=True)
        rate_limiter.record_attempt(key, failed=True)

        # Successful attempt should reset
        rate_limiter.record_attempt(key, failed=False)

        assert len(rate_limiter._attempts.get(key, [])) == 0


class TestAuthenticatedUser:
    """Test AuthenticatedUser class"""

    def test_authenticated_user_creation(self):
        """Test creating an authenticated user"""
        user = AuthenticatedUser(
            user_id="test-123",
            email="test@example.com",
            institution_id="inst-456",
            role="student",
            permissions=["read:cases", "create:sessions"],
        )

        assert user.user_id == "test-123"
        assert user.email == "test@example.com"
        assert user.institution_id == "inst-456"
        assert user.role == "student"
        assert "read:cases" in user.permissions


class TestErrorCreation:
    """Test error creation utilities"""

    def test_create_authentication_error(self):
        """Test authentication error creation"""
        error = create_authentication_error(
            "login_failed", "Invalid credentials", context={"email": "test@example.com"}
        )

        assert isinstance(error, AuthenticationError)
        assert error.error_code == "login_failed"
        assert error.message == "Invalid credentials"
        assert error.context["email"] == "test@example.com"

    def test_create_rate_limit_error(self):
        """Test rate limit error creation"""
        error = create_rate_limit_error(
            "too_many_requests",
            "Rate limit exceeded",
            limit_type="login_attempts",
            current_usage=6,
            limit_threshold=5,
        )

        assert isinstance(error, RateLimitError)
        assert error.error_code == "too_many_requests"
        assert error.limit_type == "login_attempts"
        assert error.current_usage == 6
        assert error.limit_threshold == 5

    def test_create_validation_error(self):
        """Test validation error creation"""
        field_errors = {"email": "Invalid email format", "password": "Too short"}

        error = create_validation_error(
            "validation_failed", "Form validation failed", field_errors=field_errors
        )

        assert error.error_code == "validation_failed"
        assert error.field_errors == field_errors
        assert set(error.invalid_fields) == {"email", "password"}


class TestPasswordValidation:
    """Test password validation logic"""

    def test_password_strength_enum(self):
        """Test password strength enumeration"""
        from src.schemas.requests import PasswordStrength

        assert PasswordStrength.WEAK == "weak"
        assert PasswordStrength.MEDIUM == "medium"
        assert PasswordStrength.STRONG == "strong"

    def test_login_request_validation(self):
        """Test login request validation"""
        from src.schemas.requests import LoginRequest

        # Valid request
        request = LoginRequest(email="test@example.com", password="SecurePw123")

        assert request.email == "test@example.com"
        assert request.password == "SecurePw123"

    def test_register_request_validation(self):
        """Test register request validation"""
        from src.schemas.requests import RegisterRequest

        request = RegisterRequest(
            email="newuser@example.com",
            password="SecurePw123",
            name="Test User",
            institution_id=uuid4(),
        )

        assert request.email == "newuser@example.com"
        assert request.name == "Test User"
        assert isinstance(request.institution_id, uuid4().__class__)


if __name__ == "__main__":
    pytest.main([__file__])
