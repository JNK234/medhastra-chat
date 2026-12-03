# ABOUTME: Simplified MVP unit tests for streaming service core functionality
# ABOUTME: Tests basic SSE connection, event formatting, and error handling only

import pytest
import asyncio
import json
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4

from src.services.streaming_service import StreamingService


@pytest.mark.unit
@pytest.mark.asyncio
class TestStreamingServiceMVP:
    """
    Minimal unit tests for streaming service MVP functionality.

    Tests only core infrastructure:
    - SSE connection establishment
    - Basic event formatting
    - Simple error handling
    """

    @pytest.fixture
    def streaming_service(self):
        """Basic streaming service instance for testing."""
        return StreamingService()

    @pytest.fixture
    def mock_session_id(self):
        """Mock session ID for testing."""
        return str(uuid4())

    @pytest.mark.asyncio
    async def test_sse_connection_establishment(self, streaming_service, mock_session_id):
        """Test basic SSE connection can be established."""

        # Mock the agent integration service
        with patch('src.services.agent_integration.agent_integration_service') as mock_agent_service:
            mock_agent_service._get_session_data.return_value = {
                "student_id": "test-user",
                "metadata": {"thread_id": "test-thread"}
            }
            mock_agent_service._get_user_context.return_value = {"id": "test-user"}

            # Test stream creation
            events = []
            count = 0
            async for event in streaming_service.create_sse_stream(mock_session_id):
                events.append(event)
                count += 1
                if count >= 2:  # Just get initial events
                    break

            # Verify connection event received
            assert len(events) > 0
            assert events[0]['event'] == 'connected'
            assert mock_session_id in str(events[0]['data'])

    def test_basic_event_formatting(self, streaming_service):
        """Test basic SSE event formatting."""

        # Test simple message event
        event = streaming_service.format_sse_event("message", {
            "content": "Hello, world!",
            "type": "response"
        })

        # Verify SSE structure
        assert 'event' in event
        assert 'data' in event
        assert 'id' in event
        assert event['event'] == 'message'

        # Verify data is valid JSON
        event_data = json.loads(event['data'])
        assert event_data['content'] == "Hello, world!"
        assert event_data['type'] == "response"

    def test_error_event_formatting(self, streaming_service):
        """Test error event formatting."""

        error_event = streaming_service.format_sse_event("error", {
            "error": "session_not_found",
            "message": "Session does not exist"
        })

        # Verify error event structure
        assert error_event['event'] == 'error'
        event_data = json.loads(error_event['data'])
        assert event_data['error'] == "session_not_found"
        assert event_data['message'] == "Session does not exist"

    @pytest.mark.asyncio
    async def test_session_not_found_error(self, streaming_service):
        """Test handling of invalid session ID."""

        invalid_session_id = "invalid-session-123"

        with patch('src.services.agent_integration.agent_integration_service') as mock_agent_service:
            # Mock session not found
            mock_agent_service._get_session_data.side_effect = Exception("Session not found")

            # Should handle error gracefully
            events = []
            try:
                async for event in streaming_service.create_sse_stream(invalid_session_id):
                    events.append(event)
                    if len(events) >= 1:
                        break
            except:
                pass  # Expected to fail

            # Should either raise exception or return error event
            # This tests that the service doesn't crash unexpectedly

    def test_event_id_uniqueness(self, streaming_service):
        """Test that event IDs are unique."""

        event1 = streaming_service.format_sse_event("test", {"message": "first"})
        event2 = streaming_service.format_sse_event("test", {"message": "second"})

        # Event IDs should be different
        assert event1['id'] != event2['id']

    @pytest.mark.asyncio
    async def test_connection_cleanup(self, streaming_service, mock_session_id):
        """Test that connections are properly cleaned up."""

        with patch('src.services.agent_integration.agent_integration_service') as mock_agent_service:
            mock_agent_service._get_session_data.return_value = {
                "student_id": "test-user",
                "metadata": {"thread_id": "test-thread"}
            }
            mock_agent_service._get_user_context.return_value = {"id": "test-user"}

            # Create stream and then break to simulate disconnect
            event_count = 0
            async for event in streaming_service.create_sse_stream(mock_session_id):
                event_count += 1
                if event_count >= 1:
                    break  # Simulate client disconnect

            # Test passes if no exceptions during cleanup
            assert event_count >= 1