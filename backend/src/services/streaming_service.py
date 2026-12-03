# ABOUTME: Streaming service adapter (T056a) - Bridges SSE endpoint with agent orchestrator
# ABOUTME: Provides real-time streaming integration for medical training agent interactions

import asyncio
import json
import logging
from collections import deque
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

from fastapi import Request

from . import agent_integration
from .agent_orchestrator import AgentOrchestrator, SessionNotFoundError
from .streaming.stream_aggregator import StreamAggregator

logger = logging.getLogger(__name__)


class StreamingService:
    """
    Streaming service for real-time agent interactions (T056a)
    
    Bridges the SSE endpoint with the agent orchestrator to provide:
    - Real-time streaming of agent responses via SSE
    - Token aggregation for smooth sentence delivery
    - Backpressure handling for slow clients
    - Medical training specific event formatting
    
    This service acts as the primary adapter between the REST API
    streaming endpoints and the LangGraph agent orchestrator.
    """

    def __init__(self):
        """Initialize streaming service with dependencies"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.orchestrator = AgentOrchestrator()
        self.aggregator = StreamAggregator()

        # Queue management for backpressure
        self.message_queues: dict[str, asyncio.Queue] = {}
        self.queue_size_limit = 100  # Maximum queue size before throttling

        # Token buffering for sentence aggregation
        self.token_buffers: dict[str, deque] = {}
        self.sentence_delimiters = {'.', '!', '?', '\n'}

    async def create_sse_stream(
        self,
        session_id: str,
        request: Request | None = None
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Create SSE stream for real-time agent interactions
        
        Connects to agent_orchestrator.stream_agent_interaction() and yields
        properly formatted SSE events for frontend consumption.
        
        Args:
            session_id: Training session identifier
            request: Optional FastAPI request for disconnect detection
        
        Yields:
            SSE-formatted event dictionaries containing:
            - event: Event type (agent_response, state_update, error, etc.)
            - data: JSON-serialized event data
            - id: Optional event ID for reconnection support
        
        Raises:
            SessionNotFoundError: If session doesn't exist
        """
        try:
            self.logger.info(f"Creating SSE stream for session: {session_id}")

            # Get session data to retrieve thread_id
            session_data = agent_integration.agent_integration_service._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get thread_id from session metadata
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if not thread_id:
                # Initialize agents if not done
                success = await agent_integration.agent_integration_service.initialize_agents(session_id)
                if not success:
                    raise SessionNotFoundError(f"Failed to initialize session {session_id}")

                # Retrieve thread_id after initialization
                session_data = agent_integration.agent_integration_service._get_session_data(session_id)
                thread_id = session_data["metadata"]["thread_id"]

            # Get user context for the session
            user = agent_integration.agent_integration_service._get_user_context(
                session_data["student_id"]
            )

            # Initialize message queue for this stream
            queue_key = f"{session_id}_{datetime.now().timestamp()}"
            self.message_queues[queue_key] = asyncio.Queue(maxsize=self.queue_size_limit)

            # Initialize token buffer for sentence aggregation
            self.token_buffers[queue_key] = deque()

            try:
                # Send initial connection event
                yield {
                    "event": "connected",
                    "data": json.dumps({
                        "session_id": session_id,
                        "thread_id": thread_id,
                        "timestamp": datetime.now().isoformat(),
                        "phases": [
                            "history_collection",
                            "review_of_systems",
                            "physical_examination",
                            "differential_diagnosis",
                            "lab_work_imaging",
                            "assessment",
                            "treatment_planning"
                        ]
                    }),
                    "id": f"conn_{session_id}_{datetime.now().timestamp()}"
                }

                # Keep track of last activity for ping intervals
                last_activity = asyncio.get_event_loop().time()
                ping_interval = 30  # seconds

                # Main streaming loop
                while True:
                    # Check for client disconnect
                    if request and await request.is_disconnected():
                        self.logger.info(f"Client disconnected for session {session_id}")
                        break

                    # Check message queue for new events
                    try:
                        # Non-blocking check with timeout
                        message = await asyncio.wait_for(
                            self.message_queues[queue_key].get(),
                            timeout=0.5
                        )

                        # Process and yield the message
                        if message["type"] == "agent_response":
                            # Aggregate tokens if streaming
                            if message.get("is_streaming", False):
                                aggregated = await self.aggregate_token_stream(
                                    message.get("content", ""),
                                    queue_key
                                )
                                if aggregated:
                                    message["content"] = aggregated
                                    yield self.format_sse_event("message", message)
                            else:
                                yield self.format_sse_event("message", message)

                        elif message["type"] == "state_update":
                            yield self.format_sse_event("phase_change", message)

                        elif message["type"] == "score_update":
                            yield self.format_sse_event("score", message)

                        elif message["type"] == "error":
                            yield self.format_sse_event("error", message)

                        else:
                            # Generic event passthrough
                            yield self.format_sse_event(
                                message.get("type", "update"),
                                message
                            )

                        last_activity = asyncio.get_event_loop().time()

                    except TimeoutError:
                        # No messages in queue, check if we need to send ping
                        current_time = asyncio.get_event_loop().time()
                        if current_time - last_activity > ping_interval:
                            yield self.format_sse_event("ping", {
                                "timestamp": datetime.now().isoformat()
                            })
                            last_activity = current_time

                    # Small delay to prevent busy waiting
                    await asyncio.sleep(0.01)

                    # Check backpressure
                    if await self.handle_backpressure(queue_key):
                        # Throttle if queue is getting full
                        await asyncio.sleep(0.5)

            finally:
                # Cleanup resources
                self.message_queues.pop(queue_key, None)
                self.token_buffers.pop(queue_key, None)

                # Send disconnect event
                yield self.format_sse_event("disconnected", {
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat()
                })

        except SessionNotFoundError as e:
            self.logger.error(f"Session not found: {str(e)}")
            yield self.format_sse_event("error", {
                "error": str(e),
                "recoverable": False,
                "timestamp": datetime.now().isoformat()
            })
        except Exception as e:
            self.logger.error(f"SSE stream error for session {session_id}: {str(e)}")
            yield self.format_sse_event("error", {
                "error": f"Stream error: {str(e)}",
                "recoverable": True,
                "timestamp": datetime.now().isoformat()
            })

    def format_sse_event(self, event_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """
        Format data for SSE protocol compliance
        
        Formats event data according to SSE specification with proper
        event types and JSON serialization.
        
        Args:
            event_type: Type of event (message, phase_change, score_update, error, ping)
            data: Event data to be sent
        
        Returns:
            Dictionary with SSE fields:
            - event: Event type for client-side event listeners
            - data: JSON-serialized event data
            - id: Optional event ID for Last-Event-ID support
        """
        # Generate event ID for reconnection support
        event_id = f"{event_type}_{datetime.now().timestamp()}"

        # Add timestamp if not present
        if "timestamp" not in data:
            data["timestamp"] = datetime.now().isoformat()

        # Format according to event type
        if event_type == "message":
            # Agent response messages
            formatted_data = {
                "agent": data.get("agent", "unknown"),
                "content": data.get("content", ""),
                "phase": data.get("phase", "unknown"),
                "metadata": {
                    "requires_response": data.get("requires_response", False),
                    "is_intervention": data.get("is_intervention", False),
                    "confidence": data.get("confidence", 1.0)
                },
                **data
            }
        elif event_type == "phase_change":
            # Phase transition events
            formatted_data = {
                "previous_phase": data.get("previous_phase"),
                "new_phase": data.get("current_phase"),
                "phases_completed": data.get("phases_completed", []),
                "progress_percentage": len(data.get("phases_completed", [])) / 7 * 100,
                **data
            }
        elif event_type == "score_update":
            # Score and assessment updates
            formatted_data = {
                "overall_score": data.get("overall_score", 0.0),
                "phase_scores": data.get("phase_scores", {}),
                "feedback": data.get("feedback", ""),
                "improvements_needed": data.get("improvements_needed", []),
                **data
            }
        elif event_type == "error":
            # Error events with recovery information
            formatted_data = {
                "error": data.get("error", "Unknown error"),
                "recoverable": data.get("recoverable", True),
                "suggestions": data.get("suggestions", []),
                "retry_after": data.get("retry_after", 5),
                **data
            }
        else:
            # Generic event formatting
            formatted_data = data

        return {
            "event": event_type,
            "data": json.dumps(formatted_data, default=str),
            "id": event_id
        }

    async def handle_backpressure(self, queue_key: str) -> bool:
        """
        Handle backpressure for slow clients
        
        Monitors queue size and implements throttling to prevent
        memory issues with slow-consuming clients.
        
        Args:
            queue_key: Unique identifier for the message queue
        
        Returns:
            bool: True if throttling should be applied, False otherwise
        """
        if queue_key not in self.message_queues:
            return False

        queue = self.message_queues[queue_key]
        queue_size = queue.qsize()

        # Calculate throttle threshold (80% of limit)
        throttle_threshold = int(self.queue_size_limit * 0.8)

        if queue_size >= throttle_threshold:
            self.logger.warning(
                f"Backpressure detected for {queue_key}: "
                f"Queue size {queue_size}/{self.queue_size_limit}"
            )

            # If queue is completely full, drop oldest messages
            if queue_size >= self.queue_size_limit:
                try:
                    # Remove oldest message to make room
                    queue.get_nowait()
                    self.logger.warning("Dropped oldest message due to backpressure")
                except asyncio.QueueEmpty:
                    pass

            return True  # Apply throttling

        return False  # No throttling needed

    async def aggregate_token_stream(self, tokens: str, buffer_key: str) -> str | None:
        """
        Aggregate streaming tokens into complete sentences
        
        Buffers partial tokens and returns complete sentences for
        smoother user experience in the frontend.
        
        Args:
            tokens: Incoming token string to aggregate
            buffer_key: Unique identifier for the token buffer
        
        Returns:
            Complete sentence(s) if available, None if still buffering
        """
        if buffer_key not in self.token_buffers:
            self.token_buffers[buffer_key] = deque()

        buffer = self.token_buffers[buffer_key]
        buffer.append(tokens)

        # Check if we have complete sentences
        current_text = ''.join(buffer)

        # Find last sentence delimiter
        last_delimiter_idx = -1
        for delimiter in self.sentence_delimiters:
            idx = current_text.rfind(delimiter)
            if idx > last_delimiter_idx:
                last_delimiter_idx = idx

        # If we found a complete sentence
        if last_delimiter_idx >= 0:
            # Extract complete sentences
            complete_text = current_text[:last_delimiter_idx + 1]

            # Keep remainder in buffer
            remainder = current_text[last_delimiter_idx + 1:]
            buffer.clear()
            if remainder.strip():
                buffer.append(remainder)

            return complete_text.strip()

        # If buffer is getting too large, flush it anyway
        if len(current_text) > 500:  # Characters
            buffer.clear()
            return current_text.strip()

        # Still buffering
        return None

    async def process_agent_message(
        self,
        session_id: str,
        user_message: str,
        queue_key: str | None = None
    ) -> None:
        """
        Process a user message through the agent system and queue responses
        
        This method connects to the agent orchestrator to process messages
        and queues the responses for SSE streaming.
        
        Args:
            session_id: Training session identifier
            user_message: Student's input message
            queue_key: Optional queue key for streaming responses
        """
        try:
            # Get session data
            session_data = agent_integration.agent_integration_service._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get thread_id
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if not thread_id:
                raise SessionNotFoundError(f"Session {session_id} not initialized")

            # Get user context
            user = agent_integration.agent_integration_service._get_user_context(
                session_data["student_id"]
            )

            # Stream agent interactions
            async for chunk in self.orchestrator.stream_agent_interaction(
                user=user,
                thread_id=thread_id,
                user_input=user_message
            ):
                # Queue the chunk for SSE streaming if queue exists
                if queue_key and queue_key in self.message_queues:
                    try:
                        # Convert orchestrator format to SSE format
                        sse_event = {
                            "type": chunk.get("type", "update"),
                            "agent": chunk.get("agent"),
                            "content": chunk.get("content"),
                            "phase": chunk.get("phase"),
                            "metadata": chunk.get("metadata", {}),
                            "timestamp": chunk.get("timestamp")
                        }

                        # Put in queue with timeout to prevent blocking
                        await asyncio.wait_for(
                            self.message_queues[queue_key].put(sse_event),
                            timeout=1.0
                        )
                    except TimeoutError:
                        self.logger.warning(f"Queue full, dropping message for {session_id}")

        except Exception as e:
            self.logger.error(f"Error processing agent message: {str(e)}")
            # Queue error event if possible
            if queue_key and queue_key in self.message_queues:
                error_event = {
                    "type": "error",
                    "error": str(e),
                    "recoverable": True,
                    "timestamp": datetime.now().isoformat()
                }
                try:
                    await self.message_queues[queue_key].put(error_event)
                except:
                    pass


# Global streaming service instance
streaming_service = StreamingService()
