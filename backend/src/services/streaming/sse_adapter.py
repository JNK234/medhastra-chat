# ABOUTME: Server-Sent Events adapter for real-time LangGraph streaming to frontend
# ABOUTME: Handles SSE formatting, connection management, and medical training conversation flow

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

from fastapi import Request
from fastapi.responses import StreamingResponse

from ...database.connection import AuthenticatedUser

logger = logging.getLogger(__name__)


class SSEConnectionError(Exception):
    """Raised when SSE connection fails"""

    pass


class SSEAdapter:
    """
    Server-Sent Events adapter for real-time medical training streaming

    Features:
    - Real-time agent response streaming
    - Connection lifecycle management
    - Client reconnection handling
    - Medical training specific event formatting
    - Error recovery and graceful degradation
    """

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.active_connections: set[str] = set()
        self.connection_metadata: dict[str, dict[str, Any]] = {}

    async def create_sse_stream(
        self,
        request: Request,
        user: AuthenticatedUser,
        event_generator: AsyncGenerator[dict[str, Any], None],
        connection_timeout: int = 300,  # 5 minutes
        heartbeat_interval: int = 30,  # 30 seconds
    ) -> StreamingResponse:
        """
        Create SSE stream response for medical training session

        Args:
            request: FastAPI request object
            user: Authenticated user context
            event_generator: Async generator of events to stream
            connection_timeout: Connection timeout in seconds
            heartbeat_interval: Heartbeat interval in seconds

        Returns:
            StreamingResponse with SSE format
        """
        connection_id = str(uuid.uuid4())
        self.active_connections.add(connection_id)

        # Store connection metadata
        self.connection_metadata[connection_id] = {
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "client_ip": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown"),
            "connected_at": datetime.now(),
            "last_activity": datetime.now(),
        }

        self.logger.info(
            f"SSE connection established: {connection_id} for user: {user.user_id}"
        )

        try:
            return StreamingResponse(
                self._stream_events(
                    connection_id,
                    user,
                    event_generator,
                    connection_timeout,
                    heartbeat_interval,
                ),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "Cache-Control",
                    "X-Connection-ID": connection_id,
                },
            )
        except Exception as e:
            self.logger.error(f"Failed to create SSE stream: {str(e)}")
            self._cleanup_connection(connection_id)
            raise SSEConnectionError(f"SSE stream creation failed: {str(e)}") from e

    async def create_session_stream(
        self, session_id: str, last_event_id: str = None, request: Request = None
    ):
        """
        Create SSE stream for session-specific agent responses.

        This method generates mock SSE events for testing real-time communication.
        In production, this would integrate with the agent orchestrator.

        Args:
            session_id: Training session identifier
            last_event_id: Optional last event ID for reconnection
            request: FastAPI request object for disconnect detection

        Yields:
            SSE event dictionaries
        """
        import asyncio

        # Mock SSE events for testing
        events = [
            {
                "id": "msg_001",
                "event": "agent_response",
                "data": {
                    "agent_type": "patient",
                    "response": "Hello, I've been experiencing chest pain for the past 2 hours.",
                    "phase": "history_collection",
                    "timestamp": "2025-09-10T18:30:00Z",
                    "is_streaming": True,
                    "chunk_index": 0,
                },
            },
            {
                "id": "msg_002",
                "event": "agent_response",
                "data": {
                    "agent_type": "patient",
                    "response": "The pain is sharp and gets worse when I breathe deeply.",
                    "phase": "history_collection",
                    "timestamp": "2025-09-10T18:30:02Z",
                    "is_streaming": True,
                    "chunk_index": 1,
                },
            },
            {
                "id": "msg_003",
                "event": "phase_update",
                "data": {
                    "new_phase": "physical_examination",
                    "timestamp": "2025-09-10T18:30:05Z",
                },
            },
        ]

        # Yield events with realistic timing
        for event in events:
            if request and await request.is_disconnected():
                break

            yield event
            await asyncio.sleep(1)  # Realistic delay between messages

        # Send completion event
        yield {
            "id": "complete",
            "event": "stream_complete",
            "data": {
                "session_id": session_id,
                "total_events": len(events),
                "timestamp": "2025-09-10T18:30:10Z",
            },
        }

    async def _stream_events(
        self,
        connection_id: str,
        user: AuthenticatedUser,
        event_generator: AsyncGenerator[dict[str, Any], None],
        connection_timeout: int,
        heartbeat_interval: int,
    ) -> AsyncGenerator[str, None]:
        """
        Internal method to stream formatted SSE events

        Args:
            connection_id: Unique connection identifier
            user: Authenticated user context
            event_generator: Source event generator
            connection_timeout: Connection timeout in seconds
            heartbeat_interval: Heartbeat interval in seconds

        Yields:
            Formatted SSE event strings
        """
        try:
            # Send connection established event
            yield self._format_sse_event(
                event_type="connection_established",
                data={
                    "connection_id": connection_id,
                    "timestamp": datetime.now().isoformat(),
                    "user_id": user.user_id,
                    "heartbeat_interval": heartbeat_interval,
                },
                event_id=f"{connection_id}_connect",
            )

            # Set up heartbeat task
            heartbeat_task = asyncio.create_task(
                self._send_heartbeat(connection_id, heartbeat_interval)
            )

            # Set up timeout task
            timeout_task = asyncio.create_task(
                self._handle_timeout(connection_id, connection_timeout)
            )

            try:
                # Stream events from generator
                async for event in event_generator:
                    if connection_id not in self.active_connections:
                        self.logger.info(
                            f"Connection {connection_id} closed, stopping stream"
                        )
                        break

                    # Update last activity
                    if connection_id in self.connection_metadata:
                        self.connection_metadata[connection_id][
                            "last_activity"
                        ] = datetime.now()

                    # Format and yield event
                    formatted_event = await self._process_training_event(
                        connection_id, user, event
                    )
                    if formatted_event:
                        yield formatted_event

                    # Add small delay to prevent overwhelming client
                    await asyncio.sleep(0.01)

                # Send stream completion event
                yield self._format_sse_event(
                    event_type="stream_complete",
                    data={
                        "connection_id": connection_id,
                        "timestamp": datetime.now().isoformat(),
                        "reason": "normal_completion",
                    },
                )

            finally:
                # Clean up tasks
                heartbeat_task.cancel()
                timeout_task.cancel()

                try:
                    await heartbeat_task
                except asyncio.CancelledError:
                    pass
                try:
                    await timeout_task
                except asyncio.CancelledError:
                    pass

        except asyncio.CancelledError:
            self.logger.info(f"SSE stream cancelled for connection: {connection_id}")
            yield self._format_sse_event(
                event_type="stream_cancelled",
                data={
                    "connection_id": connection_id,
                    "timestamp": datetime.now().isoformat(),
                    "reason": "client_disconnection",
                },
            )
        except Exception as e:
            self.logger.error(
                f"SSE stream error for connection {connection_id}: {str(e)}"
            )
            yield self._format_sse_event(
                event_type="stream_error",
                data={
                    "connection_id": connection_id,
                    "timestamp": datetime.now().isoformat(),
                    "error": str(e),
                    "recoverable": True,
                },
            )
        finally:
            self._cleanup_connection(connection_id)

    async def _process_training_event(
        self, connection_id: str, user: AuthenticatedUser, event: dict[str, Any]
    ) -> str | None:
        """
        Process and format medical training events for SSE transmission

        Args:
            connection_id: Connection identifier
            user: Authenticated user context
            event: Raw event from agent orchestrator

        Returns:
            Formatted SSE event string or None if event should be filtered
        """
        try:
            event_type = event.get("type", "unknown")

            # Add common metadata
            event_data = {
                **event,
                "connection_id": connection_id,
                "user_id": user.user_id,
                "server_timestamp": datetime.now().isoformat(),
            }

            # Process specific event types
            if event_type == "agent_response":
                return await self._format_agent_response(connection_id, event_data)
            elif event_type == "state_update":
                return await self._format_state_update(connection_id, event_data)
            elif event_type == "error":
                return await self._format_error_event(connection_id, event_data)
            elif event_type == "retry_attempt":
                return await self._format_retry_event(connection_id, event_data)
            else:
                # Generic event formatting
                return self._format_sse_event(
                    event_type=event_type,
                    data=event_data,
                    event_id=f"{connection_id}_{event_type}_{datetime.now().timestamp()}",
                )

        except Exception as e:
            self.logger.error(f"Failed to process training event: {str(e)}")
            return self._format_sse_event(
                event_type="processing_error",
                data={
                    "connection_id": connection_id,
                    "timestamp": datetime.now().isoformat(),
                    "error": f"Event processing failed: {str(e)}",
                    "original_event_type": event.get("type", "unknown"),
                },
            )

    async def _format_agent_response(
        self, connection_id: str, event_data: dict[str, Any]
    ) -> str:
        """Format agent response for medical training UI"""
        # Extract agent-specific styling hints
        agent = event_data.get("agent", "unknown")
        event_data.get("node", "unknown")
        content = event_data.get("content", "")

        # Add medical training specific metadata
        formatted_data = {
            **event_data,
            "ui_hints": {
                "agent_color": self._get_agent_color(agent),
                "agent_avatar": self._get_agent_avatar(agent),
                "priority": self._get_message_priority(event_data),
                "requires_user_action": agent == "trainer"
                and "question" in content.lower(),
            },
            "medical_context": {
                "phase": event_data.get("phase", "unknown"),
                "intervention": event_data.get("metadata", {}).get(
                    "trainer_intervention", False
                ),
                "phase_transition": event_data.get("metadata", {}).get(
                    "phase_transition", False
                ),
            },
        }

        return self._format_sse_event(
            event_type="agent_response",
            data=formatted_data,
            event_id=f"{connection_id}_response_{datetime.now().timestamp()}",
        )

    async def _format_state_update(
        self, connection_id: str, event_data: dict[str, Any]
    ) -> str:
        """Format state update for medical training progress tracking"""
        formatted_data = {
            **event_data,
            "ui_hints": {
                "update_progress_bar": True,
                "flash_phase_indicator": event_data.get("current_phase")
                != event_data.get("previous_phase"),
                "celebrate_completion": event_data.get("session_complete", False),
            },
            "progress_metrics": {
                "current_phase": event_data.get("current_phase"),
                "overall_score": event_data.get("overall_score", 0.0),
                "phases_completed": len(event_data.get("phases_completed", [])),
                "total_phases": 7,
                "completion_percentage": (
                    len(event_data.get("phases_completed", [])) / 7
                )
                * 100,
            },
        }

        return self._format_sse_event(
            event_type="state_update",
            data=formatted_data,
            event_id=f"{connection_id}_state_{datetime.now().timestamp()}",
        )

    async def _format_error_event(
        self, connection_id: str, event_data: dict[str, Any]
    ) -> str:
        """Format error event with recovery suggestions"""
        error_message = event_data.get("message", "Unknown error occurred")
        recoverable = event_data.get("recoverable", True)

        formatted_data = {
            **event_data,
            "ui_hints": {
                "show_notification": True,
                "notification_type": "warning" if recoverable else "error",
                "auto_dismiss": recoverable,
                "show_retry_button": recoverable,
            },
            "recovery_suggestions": self._get_error_recovery_suggestions(
                error_message, recoverable
            ),
        }

        return self._format_sse_event(
            event_type="error",
            data=formatted_data,
            event_id=f"{connection_id}_error_{datetime.now().timestamp()}",
        )

    async def _format_retry_event(
        self, connection_id: str, event_data: dict[str, Any]
    ) -> str:
        """Format retry attempt event"""
        formatted_data = {
            **event_data,
            "ui_hints": {
                "show_loading_indicator": True,
                "show_retry_progress": True,
                "disable_user_input": True,
            },
        }

        return self._format_sse_event(
            event_type="retry_attempt",
            data=formatted_data,
            event_id=f"{connection_id}_retry_{event_data.get('attempt', 0)}",
        )

    async def _send_heartbeat(self, connection_id: str, interval: int) -> None:
        """Send periodic heartbeat to maintain connection"""
        try:
            while connection_id in self.active_connections:
                await asyncio.sleep(interval)
                if connection_id in self.active_connections:
                    # Heartbeat is just a comment in SSE format
                    yield f": heartbeat {datetime.now().isoformat()}\n\n"
        except asyncio.CancelledError:
            pass

    async def _handle_timeout(self, connection_id: str, timeout: int) -> None:
        """Handle connection timeout"""
        try:
            await asyncio.sleep(timeout)
            if connection_id in self.active_connections:
                self.logger.warning(f"Connection {connection_id} timed out")
                self._cleanup_connection(connection_id)
        except asyncio.CancelledError:
            pass

    def _format_sse_event(
        self,
        event_type: str,
        data: dict[str, Any],
        event_id: str | None = None,
        retry: int | None = None,
    ) -> str:
        """
        Format data as SSE event string

        Args:
            event_type: Type of event
            data: Event data to serialize
            event_id: Optional event ID
            retry: Optional retry interval in milliseconds

        Returns:
            Formatted SSE event string
        """
        lines = []

        if event_id:
            lines.append(f"id: {event_id}")

        lines.append(f"event: {event_type}")

        if retry:
            lines.append(f"retry: {retry}")

        # Serialize data as JSON
        json_data = json.dumps(data, default=str, separators=(",", ":"))
        lines.append(f"data: {json_data}")

        return "\n".join(lines) + "\n\n"

    def _cleanup_connection(self, connection_id: str) -> None:
        """Clean up connection resources"""
        self.active_connections.discard(connection_id)
        self.connection_metadata.pop(connection_id, None)

        self.logger.info(f"SSE connection cleaned up: {connection_id}")

    def _get_agent_color(self, agent: str) -> str:
        """Get UI color for agent type"""
        colors = {
            "patient": "#3B82F6",  # Blue
            "trainer": "#10B981",  # Green
            "student": "#6366F1",  # Indigo
            "system": "#6B7280",  # Gray
        }
        return colors.get(agent, "#6B7280")

    def _get_agent_avatar(self, agent: str) -> str:
        """Get avatar identifier for agent type"""
        avatars = {
            "patient": "👤",
            "trainer": "👨‍⚕️",
            "student": "👩‍🎓",
            "system": "🔧",
        }
        return avatars.get(agent, "🤖")

    def _get_message_priority(self, event_data: dict[str, Any]) -> str:
        """Determine message priority for UI"""
        metadata = event_data.get("metadata", {})

        if metadata.get("trainer_intervention"):
            return "high"
        elif metadata.get("phase_transition"):
            return "medium"
        elif event_data.get("agent") == "trainer":
            return "medium"
        else:
            return "normal"

    def _get_error_recovery_suggestions(
        self, error_message: str, recoverable: bool
    ) -> list[str]:
        """Get context-aware error recovery suggestions"""
        suggestions = []

        if not recoverable:
            suggestions.append("Please refresh the page and start a new session")
            suggestions.append("Contact support if the problem persists")
        else:
            if "session not found" in error_message.lower():
                suggestions.extend(
                    [
                        "Check if your session has expired",
                        "Try refreshing the page",
                        "Start a new training session if needed",
                    ]
                )
            elif (
                "network" in error_message.lower()
                or "connection" in error_message.lower()
            ):
                suggestions.extend(
                    [
                        "Check your internet connection",
                        "Try refreshing the page",
                        "The system will automatically retry",
                    ]
                )
            elif "authentication" in error_message.lower():
                suggestions.extend(
                    [
                        "Please log in again",
                        "Your session may have expired",
                    ]
                )
            else:
                suggestions.extend(
                    [
                        "The system will automatically retry",
                        "Try refreshing if the issue persists",
                        "Your progress is automatically saved",
                    ]
                )

        return suggestions

    def get_connection_stats(self) -> dict[str, Any]:
        """Get current connection statistics"""
        now = datetime.now()

        return {
            "active_connections": len(self.active_connections),
            "connections_by_institution": {
                meta["institution_id"]: sum(
                    1
                    for m in self.connection_metadata.values()
                    if m["institution_id"] == meta["institution_id"]
                )
                for meta in self.connection_metadata.values()
            },
            "average_connection_duration": {
                conn_id: (now - meta["connected_at"]).total_seconds()
                for conn_id, meta in self.connection_metadata.items()
            },
            "last_updated": now.isoformat(),
        }


# Global SSE adapter instance
sse_adapter = SSEAdapter()
