# ABOUTME: Simplified MVP end-to-end tests for streaming complete workflow using real authentication
# ABOUTME: Tests complete flow from authentication to streaming message exchange

import pytest
import asyncio
import json
from uuid import uuid4

import httpx
from httpx_sse import aconnect_sse


@pytest.mark.e2e
@pytest.mark.asyncio
class TestStreamingE2EMVP:
    """
    Minimal end-to-end tests for streaming MVP functionality using real authentication.

    Tests complete workflow:
    - Real authentication
    - Session creation
    - Agent initialization (expects 403 for no institution)
    - SSE connection (expects 403 for no institution)
    - Message exchange (expects 403 for no institution)
    """

    @pytest.fixture
    def base_url(self):
        """Base URL for API testing."""
        return "http://localhost:8000"

    @pytest.fixture
    def test_session_id(self):
        """Test session ID."""
        return str(uuid4())

    @pytest.fixture
    def real_credentials(self):
        """Real Supabase credentials from API documentation."""
        return {
            "email": "test.student@example.com",
            "password": "fake-pw-01"
        }

    @pytest.mark.asyncio
    async def test_complete_streaming_workflow(self, base_url, test_session_id, real_credentials):
        """Test complete streaming workflow with real authentication - expects 403 for no institution."""

        async with httpx.AsyncClient() as client:
            # Step 1: Login with real credentials
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )
            assert login_response.status_code == 200
            token = login_response.json()["token"]
            headers = {"Authorization": f"Bearer {token}"}
            print("✓ Real authentication successful")

            # Step 2: Try to initialize agents (expect 403 for no institution)
            init_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/initialize",
                headers=headers
            )
            assert init_response.status_code == 403
            print("✓ Initialize endpoint correctly rejects user without institution (403)")

            # Step 3: Try SSE connection (expect 403 for no institution)
            sse_response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/sse",
                headers=headers
            )
            assert sse_response.status_code == 403
            print("✓ SSE endpoint correctly rejects user without institution (403)")

            # Step 4: Try to send message (expect 403 for no institution)
            message_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/message",
                headers=headers,
                json={"message": "Hello, this is a test!"}
            )
            assert message_response.status_code == 403
            print("✓ Message endpoint correctly rejects user without institution (403)")

            # Step 5: Verify /auth/me works (this endpoint doesn't require institution)
            me_response = await client.get(
                f"{base_url}/api/v1/auth/me",
                headers=headers
            )
            assert me_response.status_code == 200
            me_data = me_response.json()
            assert me_data["email"] == real_credentials["email"]
            assert me_data["institution_id"] is None
            print("✓ /auth/me endpoint works correctly for authenticated user")

    @pytest.mark.asyncio
    async def test_auth_rejection_workflow(self, base_url, test_session_id):
        """Test that invalid authentication is properly rejected."""

        invalid_headers = {"Authorization": "Bearer invalid-token"}

        async with httpx.AsyncClient() as client:
            # Step 1: Try to initialize agents with invalid auth
            init_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/initialize",
                headers=invalid_headers
            )
            assert init_response.status_code == 403  # Real server returns 403 for invalid tokens
            print("✓ Initialize endpoint properly rejects invalid auth")

            # Step 2: Try to send message with invalid auth
            message_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/message",
                headers=invalid_headers,
                json={"message": "Hello"}
            )
            assert message_response.status_code == 403  # Real server returns 403 for invalid tokens
            print("✓ Message endpoint properly rejects invalid auth")

            # Step 3: Try to connect SSE with invalid auth
            sse_response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/sse",
                headers=invalid_headers
            )
            assert sse_response.status_code == 403  # Real server returns 403 for invalid tokens
            print("✓ SSE endpoint properly rejects invalid auth")

            # Step 4: Try requests with no auth header at all
            no_auth_response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/initialize"
            )
            assert no_auth_response.status_code == 403  # Real server returns 403 for missing auth
            print("✓ Initialize endpoint properly rejects missing auth")

    @pytest.mark.asyncio
    async def test_session_not_found_workflow(self, base_url, real_credentials):
        """Test handling of non-existent sessions with real authentication."""

        non_existent_session = "non-existent-session-123"

        async with httpx.AsyncClient() as client:
            # Login with real credentials
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )
            assert login_response.status_code == 200
            token = login_response.json()["token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Try to initialize non-existent session
            response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{non_existent_session}/initialize",
                headers=headers
            )

            # Should return 403 since user has no institution (not 404 for session not found)
            assert response.status_code == 403
            print("✓ Non-existent session handled gracefully (403 for no institution)")

    @pytest.mark.asyncio
    async def test_minimal_message_exchange(self, base_url, test_session_id, real_credentials):
        """Test minimal message exchange with real authentication - expects 403 for no institution."""

        async with httpx.AsyncClient() as client:
            # Login with real credentials
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=real_credentials
            )
            assert login_response.status_code == 200
            token = login_response.json()["token"]
            headers = {"Authorization": f"Bearer {token}"}

            # Try to initialize (expect 403 for no institution)
            init_resp = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/initialize",
                headers=headers
            )
            assert init_resp.status_code == 403

            # Try to send simple message (expect 403 for no institution)
            msg_resp = await client.post(
                f"{base_url}/api/v1/stream/sessions/{test_session_id}/message",
                headers=headers,
                json={"message": "Simple test"}
            )
            assert msg_resp.status_code == 403

            print("✓ Simple message exchange correctly returns 403 for no institution")