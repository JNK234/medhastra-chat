# ABOUTME: Integration tests for authentication API endpoints
# ABOUTME: Tests complete authentication flow with FastAPI application and mocked Supabase

from uuid import uuid4

import pytest
from fastapi import status

from src.schemas.responses import AuthResponse


@pytest.mark.integration
class TestAuthEndpoints:
    """Integration tests for authentication endpoints"""

    @pytest.mark.asyncio
    async def test_login_endpoint_success(self, async_test_client, mock_auth_service):
        """Test successful login through API endpoint"""
        # Mock successful authentication
        mock_auth_service.login.return_value = AuthResponse(
            token="test-jwt",
            refresh_token="test-rtok",
            user={
                "id": str(uuid4()),
                "email": "test@example.com",
                "institution_id": str(uuid4()),
                "role": "student",
            },
            expires_at=1234567890,
            permissions=["read:cases"],
        )

        response = await async_test_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "SecurePw123"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "token" in data
        assert "refresh_token" in data
        assert data["user"]["email"] == "test@example.com"

    @pytest.mark.asyncio
    async def test_login_endpoint_invalid_credentials(
        self, async_test_client, mock_auth_service
    ):
        """Test login with invalid credentials"""
        from src.schemas.errors import AuthenticationError

        mock_auth_service.login.side_effect = AuthenticationError(
            error_code="login_failed",
            message="Invalid credentials",
            technical_message="Authentication failed",
            user_message="Please check your email and password",
        )

        response = await async_test_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "wrong-pw"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_login_endpoint_validation_error(self, async_test_client):
        """Test login with invalid request format"""
        response = await async_test_client.post(
            "/api/v1/auth/login", json={"email": "invalid-email", "password": ""}
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    @pytest.mark.asyncio
    async def test_register_endpoint_success(
        self, async_test_client, mock_auth_service
    ):
        """Test successful registration through API endpoint"""
        mock_auth_service.register.return_value = AuthResponse(
            token="test-jwt",
            refresh_token="test-rtok",
            user={
                "id": str(uuid4()),
                "email": "newuser@example.com",
                "institution_id": str(uuid4()),
                "role": "student",
            },
            expires_at=1234567890,
            permissions=["read:cases"],
        )

        response = await async_test_client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePw123",
                "name": "New Student",
                "institution_id": str(uuid4()),
            },
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["user"]["email"] == "newuser@example.com"

    @pytest.mark.asyncio
    async def test_register_endpoint_existing_email(
        self, async_test_client, mock_auth_service
    ):
        """Test registration with existing email"""
        from src.schemas.errors import AuthenticationError

        mock_auth_service.register.side_effect = AuthenticationError(
            error_code="email_exists",
            message="Email already registered",
            technical_message="User already exists",
            user_message="An account with this email already exists",
        )

        response = await async_test_client.post(
            "/api/v1/auth/register",
            json={
                "email": "existing@example.com",
                "password": "SecurePw123",
                "name": "Test Student",
                "institution_id": str(uuid4()),
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    @pytest.mark.asyncio
    async def test_refresh_token_endpoint_success(
        self, async_test_client, mock_auth_service
    ):
        """Test successful token refresh"""
        mock_auth_service.refresh_token.return_value = AuthResponse(
            token="new-jwt",
            refresh_token="new-rtok",
            user={
                "id": str(uuid4()),
                "email": "test@example.com",
                "institution_id": str(uuid4()),
                "role": "student",
            },
            expires_at=1234567890,
            permissions=["read:cases"],
        )

        response = await async_test_client.post(
            "/api/v1/auth/refresh", json={"refresh_token": "valid_rtok"}
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["token"] == "new-jwt"

    @pytest.mark.asyncio
    async def test_refresh_token_endpoint_invalid(
        self, async_test_client, mock_auth_service
    ):
        """Test token refresh with invalid refresh token"""
        from src.schemas.errors import AuthenticationError

        mock_auth_service.refresh_token.side_effect = AuthenticationError(
            error_code="refresh_failed",
            message="Invalid refresh token",
            technical_message="Token validation failed",
            user_message="Please login again",
        )

        response = await async_test_client.post(
            "/api/v1/auth/refresh", json={"refresh_token": "invalid-rt"}
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_logout_endpoint_success(
        self, async_test_client, mock_auth_service, auth_headers
    ):
        """Test successful logout"""
        mock_auth_service.logout.return_value = True

        response = await async_test_client.post(
            "/api/v1/auth/logout", headers=auth_headers
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"] == "Successfully logged out"

    @pytest.mark.asyncio
    async def test_logout_endpoint_unauthorized(self, async_test_client):
        """Test logout without authentication"""
        response = await async_test_client.post("/api/v1/auth/logout")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_get_current_user_success(
        self,
        async_test_client,
        mock_auth_service,
        mock_authenticated_user,
        auth_headers,
    ):
        """Test getting current user information"""
        mock_auth_service.validate_jwt.return_value = mock_authenticated_user

        response = await async_test_client.get("/api/v1/auth/me", headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["email"] == mock_authenticated_user.email
        assert data["role"] == mock_authenticated_user.role

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(
        self, async_test_client, mock_auth_service
    ):
        """Test getting current user with invalid token"""
        from src.schemas.errors import AuthenticationError

        mock_auth_service.validate_jwt.side_effect = AuthenticationError(
            error_code="invalid_token",
            message="Invalid token",
            technical_message="JWT validation failed",
            user_message="Please login again",
        )

        response = await async_test_client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer invalid_token"}
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_rate_limiting_login(self, async_test_client, mock_auth_service):
        """Test rate limiting on login endpoint"""
        from src.schemas.errors import RateLimitError

        mock_auth_service.login.side_effect = RateLimitError(
            error_code="rate_limit_exceeded",
            message="Too many login attempts",
            technical_message="Rate limit exceeded",
            user_message="Please wait before trying again",
            limit_type="requests",
            current_usage=6,
            limit_threshold=5,
            reset_time=1234567890,
        )

        response = await async_test_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com", "password": "password123"},
        )

        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    @pytest.mark.asyncio
    async def test_authentication_headers_validation(self, async_test_client):
        """Test authentication header validation"""
        # Test missing authorization header
        response = await async_test_client.get("/api/v1/auth/me")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

        # Test malformed authorization header
        response = await async_test_client.get(
            "/api/v1/auth/me", headers={"Authorization": "Invalid format"}
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    @pytest.mark.asyncio
    async def test_cors_headers(self, async_test_client):
        """Test CORS headers are properly set"""
        response = await async_test_client.options("/api/v1/auth/login")

        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers
        assert "access-control-allow-headers" in response.headers
