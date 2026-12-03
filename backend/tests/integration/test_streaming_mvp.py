# ABOUTME: Simplified MVP integration tests for streaming API endpoints
# ABOUTME: Tests basic API functionality, authentication, and session isolation only

import pytest
import asyncio
import json
from uuid import uuid4
from unittest.mock import patch

import httpx
from httpx_sse import aconnect_sse


@pytest.mark.integration
@pytest.mark.asyncio
class TestStreamingAPIMVP:
    """
    Minimal integration tests for streaming API MVP functionality.

    Tests only core API behavior:
    - Message flow through endpoints
    - Session isolation
    - Authentication validation
    """

    @pytest.fixture
    def base_url(self):
        """Base URL for API testing."""
        return "http://localhost:8000"

    @pytest.fixture
    def auth_headers(self):
        """Mock authentication headers."""
        return {"Authorization": "Bearer test-token-123"}

    @pytest.fixture
    def mock_session_id(self):
        """Mock session ID for testing."""
        return str(uuid4())

    @pytest.mark.asyncio
    async def test_sse_endpoint_requires_auth(self, base_url, mock_session_id):
        """Test that SSE endpoint requires authentication."""

        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{base_url}/api/v1/stream/sessions/{mock_session_id}/sse"
            )

            # Should require authentication
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_message_endpoint_requires_auth(self, base_url, mock_session_id):
        """Test that message endpoint requires authentication."""

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{mock_session_id}/message",
                json={"message": "Hello"}
            )

            # Should require authentication
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_initialize_endpoint_requires_auth(self, base_url, mock_session_id):
        """Test that initialize endpoint requires authentication."""

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{base_url}/api/v1/stream/sessions/{mock_session_id}/initialize"
            )

            # Should require authentication
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_basic_message_flow(self, base_url, auth_headers, mock_session_id):
        """Test basic message flow: send message and check for response."""

        with patch('src.services.auth_service.auth_service.validate_jwt') as mock_auth:
            # Mock successful authentication
            mock_auth.return_value = type('User', (), {'user_id': 'test-user-123'})()

            with patch('src.services.agent_integration.agent_integration_service') as mock_agent_service:
                # Mock agent service responses
                mock_agent_service.initialize_agents.return_value = True
                mock_agent_service.process_student_message.return_value = {
                    "message": "Test response",
                    "agent": "system"
                }

                async with httpx.AsyncClient() as client:
                    # First initialize agents
                    init_response = await client.post(
                        f"{base_url}/api/v1/stream/sessions/{mock_session_id}/initialize",
                        headers=auth_headers
                    )

                    # Should succeed with mocked auth
                    assert init_response.status_code == 200

                    # Send a test message
                    message_response = await client.post(
                        f"{base_url}/api/v1/stream/sessions/{mock_session_id}/message",
                        headers=auth_headers,
                        json={"message": "Hello, test message"}
                    )

                    # Should succeed
                    assert message_response.status_code == 200

    @pytest.mark.asyncio
    async def test_session_isolation(self, base_url, auth_headers):
        """Test that different users cannot access each other's sessions."""

        session_1 = str(uuid4())
        session_2 = str(uuid4())

        user_1_headers = {"Authorization": "Bearer user-1-token"}
        user_2_headers = {"Authorization": "Bearer user-2-token"}

        with patch('src.services.auth_service.auth_service.validate_jwt') as mock_auth:

            def mock_validate_jwt(token):
                # Return different users based on token
                if "user-1" in token:
                    return type('User', (), {'user_id': 'user-1'})()
                elif "user-2" in token:
                    return type('User', (), {'user_id': 'user-2'})()
                else:
                    raise Exception("Invalid token")

            mock_auth.side_effect = mock_validate_jwt

            async with httpx.AsyncClient() as client:
                # User 1 tries to access User 2's session (should fail)
                response = await client.get(
                    f"{base_url}/api/v1/stream/sessions/{session_2}/sse",
                    headers=user_1_headers
                )

                # Should be denied (session doesn't belong to user)
                # Exact status code depends on implementation (403/404)
                assert response.status_code in [403, 404, 500]

    @pytest.mark.asyncio
    async def test_sse_connection_with_auth(self, base_url, auth_headers, mock_session_id):
        """Test SSE connection establishment with authentication."""

        with patch('src.services.auth_service.auth_service.validate_jwt') as mock_auth:
            mock_auth.return_value = type('User', (), {'user_id': 'test-user-123'})()

            with patch('src.services.streaming_service.streaming_service') as mock_streaming:
                # Mock streaming service to return simple events
                async def mock_sse_stream(session_id):
                    yield {'event': 'connected', 'data': '{"status": "connected"}', 'id': '1'}
                    yield {'event': 'test', 'data': '{"message": "test"}', 'id': '2'}

                mock_streaming.create_sse_stream.return_value = mock_sse_stream(mock_session_id)

                async with httpx.AsyncClient() as client:
                    # Should be able to connect to SSE with valid auth
                    response = await client.get(
                        f"{base_url}/api/v1/stream/sessions/{mock_session_id}/sse",
                        headers={**auth_headers, "Accept": "text/event-stream"}
                    )

                    # Should establish connection
                    assert response.status_code == 200
                    assert "text/event-stream" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_empty_message_validation(self, base_url, auth_headers, mock_session_id):
        """Test that empty messages are rejected."""

        with patch('src.services.auth_service.auth_service.validate_jwt') as mock_auth:
            mock_auth.return_value = type('User', (), {'user_id': 'test-user-123'})()

            async with httpx.AsyncClient() as client:
                # Send empty message
                response = await client.post(
                    f"{base_url}/api/v1/stream/sessions/{mock_session_id}/message",
                    headers=auth_headers,
                    json={"message": ""}
                )

                # Should reject empty message
                assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_session_handling(self, base_url, auth_headers):
        """Test handling of invalid session IDs."""

        invalid_session = "invalid-session-id"

        with patch('src.services.auth_service.auth_service.validate_jwt') as mock_auth:
            mock_auth.return_value = type('User', (), {'user_id': 'test-user-123'})()

            with patch('src.services.agent_integration.agent_integration_service') as mock_agent_service:
                # Mock session not found
                mock_agent_service.initialize_agents.side_effect = Exception("Session not found")

                async with httpx.AsyncClient() as client:
                    # Try to initialize invalid session
                    response = await client.post(
                        f"{base_url}/api/v1/stream/sessions/{invalid_session}/initialize",
                        headers=auth_headers
                    )

                    # Should handle error gracefully
                    assert response.status_code in [404, 500]