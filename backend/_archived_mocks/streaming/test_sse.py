# ABOUTME: SSE streaming tests for medical training real-time interactions
# ABOUTME: Validates streaming event formatting, connection lifecycle, and error handling

import asyncio
from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock

import pytest

from ...src.agents.state_schema import TrainingPhase
from ...src.services.streaming.sse_adapter import SSEAdapter, SSEConnectionError
from ...src.services.streaming.stream_aggregator import (
    StreamAggregator,
    StreamProcessingError,
)


class MockSSEConnection:
    """Mock SSE connection for testing"""

    def __init__(self):
        self.connected = False
        self.events_sent = []
        self.connection_id = "test_connection_123"
        self.last_heartbeat = None
        self.closed = False

    async def send_event(self, event_type: str, data: dict[str, Any]):
        """Mock send event method"""
        if self.closed:
            raise SSEConnectionError("Connection closed")

        event = {
            "type": event_type,
            "data": data,
            "timestamp": datetime.now().isoformat(),
            "connection_id": self.connection_id,
        }

        self.events_sent.append(event)

    async def close(self):
        """Mock close connection"""
        self.closed = True
        self.connected = False

    def get_events_by_type(self, event_type: str) -> list:
        """Get events of specific type"""
        return [event for event in self.events_sent if event["type"] == event_type]


class TestSSEAdapter:
    """Test cases for SSE adapter"""

    @pytest.fixture
    def sse_adapter(self):
        """Create SSE adapter for testing"""
        return SSEAdapter()

    @pytest.fixture
    def mock_connection(self):
        """Create mock SSE connection"""
        return MockSSEConnection()

    @pytest.fixture
    def sample_state(self):
        """Create sample graph state for testing"""
        return {
            "session_id": "test_session_123",
            "student_id": "student_456",
            "current_phase": TrainingPhase.HISTORY,
            "conversation_history": [
                {
                    "role": "student",
                    "content": "What brought you to the hospital today?",
                    "timestamp": datetime.now().isoformat(),
                },
                {
                    "role": "patient",
                    "content": "I've been having chest pain for the past 2 hours.",
                    "timestamp": datetime.now().isoformat(),
                },
            ],
            "phase_progress": {"history": 25},
            "student_score": 75.5,
            "trainer_should_intervene": False,
        }

    @pytest.mark.asyncio
    async def test_sse_connection_lifecycle(self, sse_adapter, mock_connection):
        """Test SSE connection lifecycle management"""
        session_id = "test_session_123"

        # Test connection creation
        sse_adapter.connections[session_id] = mock_connection
        mock_connection.connected = True

        assert session_id in sse_adapter.connections
        assert mock_connection.connected

        # Test connection cleanup
        await sse_adapter.cleanup_connection(session_id)
        assert mock_connection.closed

    @pytest.mark.asyncio
    async def test_medical_conversation_streaming(
        self, sse_adapter, mock_connection, sample_state
    ):
        """Test streaming of medical conversation events"""
        session_id = sample_state["session_id"]
        sse_adapter.connections[session_id] = mock_connection

        # Stream conversation update
        await sse_adapter.stream_conversation_update(session_id, sample_state)

        # Verify conversation event was sent
        conversation_events = mock_connection.get_events_by_type("conversation_update")
        assert len(conversation_events) == 1

        event = conversation_events[0]
        assert event["data"]["session_id"] == session_id
        assert event["data"]["current_phase"] == TrainingPhase.HISTORY.value
        assert len(event["data"]["conversation_history"]) == 2

    @pytest.mark.asyncio
    async def test_phase_transition_streaming(
        self, sse_adapter, mock_connection, sample_state
    ):
        """Test streaming of phase transition events"""
        session_id = sample_state["session_id"]
        sse_adapter.connections[session_id] = mock_connection

        # Create phase transition data
        transition_data = {
            "from_phase": TrainingPhase.HISTORY.value,
            "to_phase": TrainingPhase.REVIEW_SYSTEMS.value,
            "score": 85.0,
            "competency_met": True,
            "feedback": "Good job on history taking. Moving to review of systems.",
        }

        # Stream phase transition
        await sse_adapter.stream_phase_transition(session_id, transition_data)

        # Verify phase transition event
        phase_events = mock_connection.get_events_by_type("phase_transition")
        assert len(phase_events) == 1

        event = phase_events[0]
        assert event["data"]["from_phase"] == TrainingPhase.HISTORY.value
        assert event["data"]["to_phase"] == TrainingPhase.REVIEW_SYSTEMS.value
        assert event["data"]["score"] == 85.0

    @pytest.mark.asyncio
    async def test_trainer_feedback_streaming(self, sse_adapter, mock_connection):
        """Test streaming of trainer feedback events"""
        session_id = "test_session_123"
        sse_adapter.connections[session_id] = mock_connection

        # Create trainer feedback
        feedback_data = {
            "feedback": "Good questioning technique. Consider asking about associated symptoms.",
            "score": 78.0,
            "strengths": ["thorough questioning", "professional manner"],
            "improvements": [
                "explore associated symptoms",
                "consider differential diagnoses",
            ],
            "phase": TrainingPhase.HISTORY.value,
        }

        # Stream trainer feedback
        await sse_adapter.stream_trainer_feedback(session_id, feedback_data)

        # Verify trainer feedback event
        feedback_events = mock_connection.get_events_by_type("trainer_feedback")
        assert len(feedback_events) == 1

        event = feedback_events[0]
        assert event["data"]["feedback"] == feedback_data["feedback"]
        assert event["data"]["score"] == 78.0
        assert len(event["data"]["strengths"]) == 2

    @pytest.mark.asyncio
    async def test_error_streaming(self, sse_adapter, mock_connection):
        """Test streaming of error events"""
        session_id = "test_session_123"
        sse_adapter.connections[session_id] = mock_connection

        # Create error data
        error_data = {
            "error_type": "agent_timeout",
            "message": "Patient agent response timed out",
            "severity": "medium",
            "recoverable": True,
            "fallback_message": "The patient is taking a moment to respond. Please wait.",
        }

        # Stream error
        await sse_adapter.stream_error(session_id, error_data)

        # Verify error event
        error_events = mock_connection.get_events_by_type("error")
        assert len(error_events) == 1

        event = error_events[0]
        assert event["data"]["error_type"] == "agent_timeout"
        assert event["data"]["recoverable"] is True

    @pytest.mark.asyncio
    async def test_heartbeat_mechanism(self, sse_adapter, mock_connection):
        """Test SSE heartbeat mechanism"""
        session_id = "test_session_123"
        sse_adapter.connections[session_id] = mock_connection

        # Send heartbeat
        await sse_adapter.send_heartbeat(session_id)

        # Verify heartbeat event
        heartbeat_events = mock_connection.get_events_by_type("heartbeat")
        assert len(heartbeat_events) == 1

        event = heartbeat_events[0]
        assert "timestamp" in event["data"]
        assert event["data"]["status"] == "alive"

    @pytest.mark.asyncio
    async def test_connection_error_handling(self, sse_adapter):
        """Test handling of connection errors"""
        session_id = "nonexistent_session"

        # Try to stream to nonexistent connection
        with pytest.raises(SSEConnectionError):
            await sse_adapter.stream_conversation_update(session_id, {})

    @pytest.mark.asyncio
    async def test_event_formatting(self, sse_adapter):
        """Test SSE event formatting"""
        # Test format_sse_event method
        event_data = {
            "message": "Test message",
            "timestamp": datetime.now().isoformat(),
        }

        formatted = sse_adapter.format_sse_event("test_event", event_data)

        # Verify formatting
        lines = formatted.split("\n")
        assert any(line.startswith("event: test_event") for line in lines)
        assert any(line.startswith("data: ") for line in lines)
        assert lines[-1] == ""  # Should end with empty line

    @pytest.mark.asyncio
    async def test_concurrent_connections(self, sse_adapter):
        """Test handling multiple concurrent SSE connections"""
        # Create multiple mock connections
        connections = {}
        for i in range(5):
            session_id = f"session_{i}"
            mock_conn = MockSSEConnection()
            mock_conn.connection_id = f"conn_{i}"
            connections[session_id] = mock_conn
            sse_adapter.connections[session_id] = mock_conn

        # Send events to all connections concurrently
        tasks = []
        for session_id in connections:
            task = sse_adapter.stream_heartbeat(session_id)
            tasks.append(task)

        await asyncio.gather(*tasks)

        # Verify all connections received events
        for _session_id, connection in connections.items():
            heartbeat_events = connection.get_events_by_type("heartbeat")
            assert len(heartbeat_events) == 1


class TestStreamAggregator:
    """Test cases for stream aggregator"""

    @pytest.fixture
    def stream_aggregator(self):
        """Create stream aggregator for testing"""
        return StreamAggregator()

    @pytest.fixture
    def mock_sse_adapter(self):
        """Create mock SSE adapter"""
        adapter = AsyncMock()
        adapter.stream_conversation_update = AsyncMock()
        adapter.stream_phase_transition = AsyncMock()
        adapter.stream_trainer_feedback = AsyncMock()
        return adapter

    @pytest.mark.asyncio
    async def test_conversation_aggregation(self, stream_aggregator, mock_sse_adapter):
        """Test aggregation of conversation events"""
        stream_aggregator.sse_adapter = mock_sse_adapter
        session_id = "test_session"

        # Simulate multiple conversation updates
        updates = [
            {"role": "student", "content": "What's your chief complaint?"},
            {"role": "patient", "content": "I have chest pain."},
            {"role": "student", "content": "When did it start?"},
            {"role": "patient", "content": "About 2 hours ago."},
        ]

        # Process updates
        for update in updates:
            await stream_aggregator.process_conversation_update(session_id, update)

        # Should aggregate and stream after delay or threshold
        await asyncio.sleep(0.1)  # Allow processing time

        # Verify aggregation occurred
        assert session_id in stream_aggregator.pending_updates

    @pytest.mark.asyncio
    async def test_batch_streaming_threshold(self, stream_aggregator, mock_sse_adapter):
        """Test batch streaming when threshold is reached"""
        stream_aggregator.sse_adapter = mock_sse_adapter
        stream_aggregator.batch_threshold = 3  # Set low threshold for testing

        session_id = "test_session"

        # Send updates to exceed threshold
        for i in range(5):
            update = {"role": "student", "content": f"Question {i}"}
            await stream_aggregator.process_conversation_update(session_id, update)

        # Should have triggered streaming
        mock_sse_adapter.stream_conversation_update.assert_called()

    @pytest.mark.asyncio
    async def test_medical_content_analysis(self, stream_aggregator):
        """Test analysis of medical content in conversations"""
        # Medical conversation content
        medical_updates = [
            {"role": "student", "content": "Can you describe your chest pain?"},
            {
                "role": "patient",
                "content": "It's crushing pain that radiates to my arm.",
            },
            {"role": "student", "content": "Any shortness of breath or nausea?"},
            {"role": "patient", "content": "Yes, I'm short of breath and sweating."},
        ]

        # Analyze medical content
        for update in medical_updates:
            analysis = stream_aggregator._analyze_medical_content(update["content"])

            if update["role"] == "patient":
                # Should detect medical symptoms
                assert analysis["contains_symptoms"] is True
                if "crushing pain" in update["content"]:
                    assert "pain" in analysis["symptoms_detected"]

    @pytest.mark.asyncio
    async def test_stream_aggregation_timeout(
        self, stream_aggregator, mock_sse_adapter
    ):
        """Test streaming aggregation timeout"""
        stream_aggregator.sse_adapter = mock_sse_adapter
        stream_aggregator.aggregation_timeout = 0.1  # Very short timeout

        session_id = "test_session"

        # Send single update
        update = {"role": "student", "content": "Single update"}
        await stream_aggregator.process_conversation_update(session_id, update)

        # Wait for timeout
        await asyncio.sleep(0.2)

        # Should have been flushed due to timeout
        # Verify by checking if pending updates were cleared
        assert len(stream_aggregator.pending_updates.get(session_id, [])) == 0

    @pytest.mark.asyncio
    async def test_error_in_streaming(self, stream_aggregator, mock_sse_adapter):
        """Test error handling in streaming operations"""
        stream_aggregator.sse_adapter = mock_sse_adapter

        # Mock SSE adapter to raise exception
        mock_sse_adapter.stream_conversation_update.side_effect = SSEConnectionError(
            "Connection lost"
        )

        session_id = "test_session"
        update = {"role": "student", "content": "Test message"}

        # Should handle error gracefully
        with pytest.raises(StreamProcessingError):
            await stream_aggregator.process_conversation_update(session_id, update)

    @pytest.mark.asyncio
    async def test_progress_tracking_aggregation(
        self, stream_aggregator, mock_sse_adapter
    ):
        """Test aggregation of progress tracking events"""
        stream_aggregator.sse_adapter = mock_sse_adapter
        session_id = "test_session"

        # Simulate progress updates
        progress_updates = [
            {"phase": "history", "progress": 25, "score": 70},
            {"phase": "history", "progress": 50, "score": 75},
            {"phase": "history", "progress": 75, "score": 80},
        ]

        # Process progress updates
        for progress in progress_updates:
            await stream_aggregator.process_progress_update(session_id, progress)

        # Should aggregate progress efficiently
        assert session_id in stream_aggregator.progress_cache

    def test_medical_terminology_detection(self, stream_aggregator):
        """Test detection of medical terminology in content"""
        medical_texts = [
            "Patient has chest pain with radiation to left arm",
            "Shortness of breath and diaphoresis present",
            "Blood pressure is 140/90, heart rate 102",
            "Normal conversation without medical terms",
        ]

        for text in medical_texts:
            analysis = stream_aggregator._analyze_medical_content(text)

            if "chest pain" in text or "shortness of breath" in text:
                assert analysis["contains_symptoms"] is True
            elif "blood pressure" in text:
                assert analysis["contains_vitals"] is True


class TestSSEIntegration:
    """Integration tests for complete SSE streaming scenarios"""

    @pytest.mark.asyncio
    async def test_complete_medical_session_streaming(self):
        """Test complete medical training session streaming"""
        # Create integrated SSE system
        sse_adapter = SSEAdapter()
        stream_aggregator = StreamAggregator()
        stream_aggregator.sse_adapter = sse_adapter

        # Mock connection
        mock_connection = MockSSEConnection()
        session_id = "integration_test_session"
        sse_adapter.connections[session_id] = mock_connection

        # Simulate complete medical interaction
        interactions = [
            {"role": "student", "content": "What brought you to the hospital today?"},
            {"role": "patient", "content": "I've been having severe chest pain."},
            {"role": "student", "content": "Can you describe the pain?"},
            {
                "role": "patient",
                "content": "It's crushing and radiates to my left arm.",
            },
            {
                "role": "trainer",
                "content": "Good questioning. Ask about associated symptoms.",
            },
            {"role": "student", "content": "Any shortness of breath or nausea?"},
            {"role": "patient", "content": "Yes, I'm short of breath and sweating."},
        ]

        # Process all interactions
        for interaction in interactions:
            await stream_aggregator.process_conversation_update(session_id, interaction)

        # Simulate phase transition
        transition_data = {
            "from_phase": "history",
            "to_phase": "review_systems",
            "score": 85,
            "feedback": "Excellent history taking skills.",
        }
        await sse_adapter.stream_phase_transition(session_id, transition_data)

        # Verify complete streaming occurred
        assert len(mock_connection.events_sent) > 0

        # Check for different event types
        event_types = [event["type"] for event in mock_connection.events_sent]
        assert "phase_transition" in event_types

    @pytest.mark.asyncio
    async def test_streaming_performance_under_load(self):
        """Test SSE streaming performance under high load"""
        sse_adapter = SSEAdapter()

        # Create many concurrent connections
        num_connections = 50
        connections = {}

        for i in range(num_connections):
            session_id = f"load_test_session_{i}"
            mock_conn = MockSSEConnection()
            connections[session_id] = mock_conn
            sse_adapter.connections[session_id] = mock_conn

        # Send events to all connections simultaneously
        start_time = datetime.now()

        tasks = []
        for session_id in connections:
            # Send multiple event types
            tasks.append(sse_adapter.stream_heartbeat(session_id))

            state = {"session_id": session_id, "current_phase": TrainingPhase.HISTORY}
            tasks.append(sse_adapter.stream_conversation_update(session_id, state))

        # Execute all tasks concurrently
        await asyncio.gather(*tasks)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        # Should complete within reasonable time (adjust threshold as needed)
        assert duration < 5.0, f"Streaming took too long: {duration}s"

        # Verify all connections received events
        for connection in connections.values():
            assert len(connection.events_sent) >= 2  # At least heartbeat + conversation

    @pytest.mark.asyncio
    async def test_streaming_with_network_interruption(self):
        """Test SSE streaming behavior with network interruptions"""
        sse_adapter = SSEAdapter()
        mock_connection = MockSSEConnection()
        session_id = "interruption_test"
        sse_adapter.connections[session_id] = mock_connection

        # Send initial event successfully
        await sse_adapter.stream_heartbeat(session_id)
        assert len(mock_connection.events_sent) == 1

        # Simulate network interruption
        mock_connection.closed = True

        # Attempt to send event after interruption
        with pytest.raises(SSEConnectionError):
            await sse_adapter.stream_heartbeat(session_id)

        # Connection should be cleaned up
        await sse_adapter.cleanup_connection(session_id)
        assert session_id not in sse_adapter.connections

    def test_sse_event_format_compliance(self):
        """Test SSE event format compliance with standard"""
        sse_adapter = SSEAdapter()

        # Test various event data types
        test_events = [
            {"type": "simple", "data": {"message": "hello"}},
            {
                "type": "complex",
                "data": {"nested": {"data": [1, 2, 3]}, "timestamp": "2024-01-01"},
            },
            {
                "type": "medical",
                "data": {
                    "symptoms": ["chest pain", "shortness of breath"],
                    "severity": "high",
                },
            },
        ]

        for event in test_events:
            formatted = sse_adapter.format_sse_event(event["type"], event["data"])

            # Verify SSE format compliance
            lines = formatted.split("\n")

            # Should have event line
            event_line = next(
                (line for line in lines if line.startswith("event:")), None
            )
            assert event_line is not None
            assert event["type"] in event_line

            # Should have data line
            data_line = next((line for line in lines if line.startswith("data:")), None)
            assert data_line is not None

            # Should end with double newline
            assert formatted.endswith("\n\n")
