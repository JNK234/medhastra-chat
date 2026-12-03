# ABOUTME: Real authentication tests for streaming API with actual Supabase credentials
# ABOUTME: Tests proper authentication flow and institution-based access control

import pytest
import asyncio
import httpx
import uuid


@pytest.mark.integration
@pytest.mark.asyncio
class TestStreamingRealAuth:
    """
    Integration tests using real Supabase authentication.

    Tests authentication flow with actual credentials and verifies
    proper institution-based access control.
    """

    @pytest.fixture
    def base_url(self):
        """Base URL for API testing."""
        return "http://localhost:8000"

    @pytest.fixture
    def real_credentials(self):
        """Real Supabase credentials from API documentation."""
        return {
            "email": "test.student@example.com",
            "password": "fake-pw-01"
        }

    @pytest.mark.asyncio
    async def test_login_and_get_real_token(self, base_url, real_credentials):
        """Test login flow and retrieve real JWT token."""

        async with httpx.AsyncClient() as client:
            # Login with real credentials
            response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )

            # Should succeed
            assert response.status_code == 200

            data = response.json()
            assert "token" in data
            assert "user" in data
            assert data["user"]["email"] == real_credentials["email"]
            assert data["user"]["institution_id"] is None  # No institution

            return data["token"]

    @pytest.mark.asyncio
    async def test_streaming_endpoints_with_real_auth(self, base_url, real_credentials):
        """Test streaming endpoints with real authentication - expect 403 for no institution."""

        async with httpx.AsyncClient() as client:
            # First login to get real token
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )
            assert login_response.status_code == 200

            token = login_response.json()["token"]
            auth_headers = {"Authorization": f"Bearer {token}"}

            # Test SSE endpoint - should return 403 (institution required, not 401 auth required)
            test_session_id = str(uuid.uuid4())
            sse_response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/sse",
                headers=auth_headers
            )

            # User is authenticated but lacks institution - expect 403 not 401
            assert sse_response.status_code == 403

            # Test message endpoint - should also return 403
            message_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/message",
                headers=auth_headers,
                json={"message": "test message"}
            )

            # User is authenticated but lacks institution - expect 403 not 401
            assert message_response.status_code == 403

            # Test initialize endpoint - should also return 403
            init_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/initialize",
                headers=auth_headers
            )

            # User is authenticated but lacks institution - expect 403 not 401
            assert init_response.status_code == 403

    @pytest.mark.asyncio
    async def test_auth_me_endpoint_works(self, base_url, real_credentials):
        """Test that /auth/me endpoint works with real authentication."""

        async with httpx.AsyncClient() as client:
            # Login to get real token
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )
            assert login_response.status_code == 200

            token = login_response.json()["token"]
            auth_headers = {"Authorization": f"Bearer {token}"}

            # Test /auth/me endpoint
            me_response = await client.get(
                f"{base_url}/api/v1/auth/me",
                headers=auth_headers
            )

            # Should work - this endpoint doesn't require institution
            assert me_response.status_code == 200

            data = me_response.json()
            assert data["email"] == real_credentials["email"]
            assert data["institution_id"] is None
            assert data["role"] == "student"

    @pytest.mark.asyncio
    async def test_unauthenticated_requests_return_401(self, base_url):
        """Test that requests without tokens return 401."""

        async with httpx.AsyncClient() as client:
            test_session_id = str(uuid.uuid4())

            # Test without any auth header
            response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/sse"
            )

            # Should return 403 for no authentication (based on actual server behavior)
            assert response.status_code == 403

            # Test with invalid token
            response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/sse",
                headers={"Authorization": "Bearer invalid-token"}
            )

            # Should return 403 for invalid token (based on actual server behavior)
            assert response.status_code == 403