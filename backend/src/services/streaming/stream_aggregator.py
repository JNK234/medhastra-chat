# ABOUTME: Stream aggregator for processing and formatting LangGraph streaming updates
# ABOUTME: Consolidates agent responses, batches updates, and formats for frontend consumption

import asyncio
import logging
from collections import defaultdict, deque
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta
from typing import Any

from ...agents.state_schema import TrainingPhase
from ...database.connection import AuthenticatedUser

logger = logging.getLogger(__name__)


class StreamProcessingError(Exception):
    """Raised when stream processing fails"""

    pass


class ConversationTurn:
    """Represents a complete conversation turn in medical training"""

    def __init__(self, turn_id: str, student_message: str, phase: TrainingPhase):
        self.turn_id = turn_id
        self.student_message = student_message
        self.phase = phase
        self.started_at = datetime.now()
        self.completed_at: datetime | None = None

        self.patient_responses: list[dict[str, Any]] = []
        self.trainer_responses: list[dict[str, Any]] = []
        self.state_updates: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []

        self.is_complete = False
        self.requires_user_action = False

    def add_agent_response(self, agent: str, response: dict[str, Any]) -> None:
        """Add agent response to this conversation turn"""
        if agent == "patient":
            self.patient_responses.append(response)
        elif agent == "trainer":
            self.trainer_responses.append(response)
            # Trainer responses often require user action
            self.requires_user_action = True

    def add_state_update(self, update: dict[str, Any]) -> None:
        """Add state update to this conversation turn"""
        self.state_updates.append(update)

    def add_error(self, error: dict[str, Any]) -> None:
        """Add error to this conversation turn"""
        self.errors.append(error)

    def mark_complete(self) -> None:
        """Mark conversation turn as complete"""
        self.is_complete = True
        self.completed_at = datetime.now()

    def get_duration(self) -> timedelta | None:
        """Get duration of conversation turn"""
        if self.completed_at:
            return self.completed_at - self.started_at
        return None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "turn_id": self.turn_id,
            "student_message": self.student_message,
            "phase": self.phase,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat()
            if self.completed_at
            else None,
            "duration_seconds": self.get_duration().total_seconds()
            if self.get_duration()
            else None,
            "patient_responses": self.patient_responses,
            "trainer_responses": self.trainer_responses,
            "state_updates": self.state_updates,
            "errors": self.errors,
            "is_complete": self.is_complete,
            "requires_user_action": self.requires_user_action,
        }


class StreamAggregator:
    """
    Stream aggregator for medical training conversations

    Features:
    - Batches related events into conversation turns
    - Filters and processes streaming updates
    - Maintains conversation context and history
    - Provides intelligent update consolidation
    - Handles medical training specific event patterns
    """

    def __init__(self, batch_timeout: float = 2.0, max_batch_size: int = 10):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Configuration
        self.batch_timeout = batch_timeout
        self.max_batch_size = max_batch_size

        # State tracking
        self.active_turns: dict[str, ConversationTurn] = {}
        self.conversation_history: dict[str, deque] = defaultdict(
            lambda: deque(maxlen=50)
        )
        self.pending_batches: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.batch_timers: dict[str, asyncio.Task] = {}

        # Event filtering
        self.filtered_events: set[str] = {
            "heartbeat",
            "connection_established",
            "debug_info",
        }

    async def process_stream(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        raw_stream: AsyncGenerator[dict[str, Any], None],
        enable_batching: bool = True,
        include_debug: bool = False,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Process raw LangGraph stream into structured conversation updates

        Args:
            user: Authenticated user context
            thread_id: Thread identifier for session
            raw_stream: Raw event stream from agent orchestrator
            enable_batching: Whether to batch related events
            include_debug: Whether to include debug information

        Yields:
            Processed and aggregated stream events
        """
        try:
            self.logger.info(f"Starting stream processing for thread: {thread_id}")

            current_turn: ConversationTurn | None = None

            async for raw_event in raw_stream:
                # Filter unwanted events
                if not include_debug and self._should_filter_event(raw_event):
                    continue

                # Process event based on type
                event_type = raw_event.get("type", "unknown")

                if event_type == "agent_response":
                    processed_event = await self._process_agent_response(
                        user, thread_id, raw_event, current_turn
                    )

                    # Start new turn if this is a student message response
                    if not current_turn and raw_event.get("agent") in [
                        "patient",
                        "trainer",
                    ]:
                        current_turn = await self._start_new_turn(thread_id, raw_event)

                    if current_turn and processed_event:
                        current_turn.add_agent_response(
                            raw_event.get("agent", "unknown"), processed_event
                        )

                    if enable_batching:
                        await self._add_to_batch(thread_id, processed_event)
                    else:
                        yield processed_event

                elif event_type == "state_update":
                    processed_event = await self._process_state_update(
                        user, thread_id, raw_event, current_turn
                    )

                    if current_turn:
                        current_turn.add_state_update(processed_event)

                    if enable_batching:
                        await self._add_to_batch(thread_id, processed_event)
                    else:
                        yield processed_event

                elif event_type == "error":
                    processed_event = await self._process_error_event(
                        user, thread_id, raw_event, current_turn
                    )

                    if current_turn:
                        current_turn.add_error(processed_event)

                    # Always yield errors immediately
                    yield processed_event

                elif event_type == "stream_complete":
                    # Complete current turn
                    if current_turn:
                        current_turn.mark_complete()
                        self.conversation_history[thread_id].append(current_turn)

                        # Yield turn summary
                        yield {
                            "type": "conversation_turn_complete",
                            "thread_id": thread_id,
                            "turn_summary": current_turn.to_dict(),
                            "timestamp": datetime.now().isoformat(),
                        }

                    # Flush any pending batches
                    if enable_batching:
                        async for batch_event in self._flush_batches(thread_id):
                            yield batch_event

                    yield await self._process_completion_event(
                        user, thread_id, raw_event
                    )
                    break

                else:
                    # Pass through other events with minimal processing
                    processed_event = await self._process_generic_event(
                        user, thread_id, raw_event
                    )

                    if enable_batching:
                        await self._add_to_batch(thread_id, processed_event)
                    else:
                        yield processed_event

            self.logger.info(f"Stream processing completed for thread: {thread_id}")

        except Exception as e:
            self.logger.error(
                f"Stream processing failed for thread {thread_id}: {str(e)}"
            )
            yield {
                "type": "stream_processing_error",
                "thread_id": thread_id,
                "error": str(e),
                "timestamp": datetime.now().isoformat(),
                "recoverable": False,
            }

    async def _process_agent_response(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        event: dict[str, Any],
        current_turn: ConversationTurn | None,
    ) -> dict[str, Any]:
        """Process agent response with medical training context"""
        agent = event.get("agent", "unknown")
        content = event.get("content", "")
        phase = event.get("phase", "unknown")

        # Analyze content for medical training patterns
        content_analysis = await self._analyze_medical_content(content, agent, phase)

        # Add conversation context
        context = await self._build_conversation_context(thread_id, agent, current_turn)

        processed_event = {
            **event,
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "content_analysis": content_analysis,
            "conversation_context": context,
            "medical_training_metadata": {
                "phase": phase,
                "agent_role": agent,
                "requires_response": content_analysis.get("requires_response", False),
                "contains_assessment": content_analysis.get(
                    "contains_assessment", False
                ),
                "difficulty_level": content_analysis.get(
                    "difficulty_level", "intermediate"
                ),
            },
        }

        return processed_event

    async def _process_state_update(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        event: dict[str, Any],
        current_turn: ConversationTurn | None,
    ) -> dict[str, Any]:
        """Process state update with progress tracking"""
        current_phase = event.get("current_phase")
        overall_score = event.get("overall_score", 0.0)
        phases_completed = event.get("phases_completed", [])

        # Calculate progress metrics
        progress_metrics = {
            "current_phase": current_phase,
            "overall_score": overall_score,
            "phases_completed_count": len(phases_completed),
            "total_phases": 7,
            "completion_percentage": (len(phases_completed) / 7) * 100,
            "phase_order": [
                "history_collection",
                "review_of_systems",
                "physical_examination",
                "differential_diagnosis",
                "lab_work_imaging",
                "assessment",
                "treatment_planning",
            ],
        }

        # Detect significant changes
        previous_state = self._get_previous_state(thread_id)
        state_changes = {
            "phase_changed": previous_state.get("current_phase") != current_phase,
            "score_increased": overall_score > previous_state.get("overall_score", 0.0),
            "new_phase_completed": len(phases_completed)
            > len(previous_state.get("phases_completed", [])),
        }

        processed_event = {
            **event,
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "progress_metrics": progress_metrics,
            "state_changes": state_changes,
            "ui_suggestions": {
                "update_progress_bar": True,
                "show_phase_transition": state_changes["phase_changed"],
                "celebrate_completion": event.get("session_complete", False),
                "highlight_score_improvement": state_changes["score_increased"],
            },
        }

        return processed_event

    async def _process_error_event(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        event: dict[str, Any],
        current_turn: ConversationTurn | None,
    ) -> dict[str, Any]:
        """Process error event with recovery context"""
        error_message = event.get("message", "Unknown error")
        recoverable = event.get("recoverable", True)

        # Classify error type
        error_classification = self._classify_error(error_message)

        # Generate recovery suggestions
        recovery_suggestions = self._generate_recovery_suggestions(
            error_classification, recoverable, current_turn
        )

        processed_event = {
            **event,
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "error_classification": error_classification,
            "recovery_suggestions": recovery_suggestions,
            "context": {
                "current_phase": current_turn.phase if current_turn else "unknown",
                "turn_id": current_turn.turn_id if current_turn else None,
                "conversation_length": len(self.conversation_history[thread_id]),
            },
        }

        return processed_event

    async def _process_completion_event(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        event: dict[str, Any],
    ) -> dict[str, Any]:
        """Process stream completion with session summary"""
        conversation_history = list(self.conversation_history[thread_id])

        # Generate session statistics
        session_stats = {
            "total_turns": len(conversation_history),
            "total_duration": sum(
                turn.get_duration().total_seconds() if turn.get_duration() else 0
                for turn in conversation_history
            ),
            "phases_covered": list({turn.phase for turn in conversation_history}),
            "error_count": sum(len(turn.errors) for turn in conversation_history),
            "trainer_interventions": sum(
                len(turn.trainer_responses) for turn in conversation_history
            ),
        }

        processed_event = {
            **event,
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "session_stats": session_stats,
            "conversation_summary": [
                turn.to_dict() for turn in conversation_history[-5:]
            ],  # Last 5 turns
        }

        # Clean up resources
        self._cleanup_session_resources(thread_id)

        return processed_event

    async def _process_generic_event(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        event: dict[str, Any],
    ) -> dict[str, Any]:
        """Process generic event with minimal enhancement"""
        return {
            **event,
            "user_id": user.user_id,
            "institution_id": user.institution_id,
            "processed_at": datetime.now().isoformat(),
        }

    async def _start_new_turn(
        self, thread_id: str, triggering_event: dict[str, Any]
    ) -> ConversationTurn:
        """Start a new conversation turn"""
        turn_id = f"{thread_id}_turn_{len(self.conversation_history[thread_id]) + 1}"
        phase = triggering_event.get("phase", "unknown")

        # Extract student message from context (this would come from the orchestrator)
        student_message = triggering_event.get("student_message", "[Student input]")

        turn = ConversationTurn(turn_id, student_message, phase)
        self.active_turns[thread_id] = turn

        return turn

    async def _add_to_batch(self, thread_id: str, event: dict[str, Any] | None) -> None:
        """Add event to batch for aggregation"""
        if not event:
            return

        self.pending_batches[thread_id].append(event)

        # Check if batch should be flushed
        if len(self.pending_batches[thread_id]) >= self.max_batch_size:
            async for batch_event in self._flush_batches(thread_id):
                yield batch_event
        else:
            # Set/reset timer for batch timeout
            if thread_id in self.batch_timers:
                self.batch_timers[thread_id].cancel()

            self.batch_timers[thread_id] = asyncio.create_task(
                self._batch_timeout_handler(thread_id)
            )

    async def _flush_batches(
        self, thread_id: str
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Flush pending batches for thread"""
        if thread_id not in self.pending_batches or not self.pending_batches[thread_id]:
            return

        batch = self.pending_batches[thread_id].copy()
        self.pending_batches[thread_id].clear()

        # Cancel timer
        if thread_id in self.batch_timers:
            self.batch_timers[thread_id].cancel()
            del self.batch_timers[thread_id]

        # Group events by type for intelligent batching
        grouped_events = defaultdict(list)
        for event in batch:
            event_type = event.get("type", "unknown")
            grouped_events[event_type].append(event)

        # Yield batched events
        for event_type, events in grouped_events.items():
            if len(events) == 1:
                yield events[0]
            else:
                yield {
                    "type": f"batched_{event_type}",
                    "thread_id": thread_id,
                    "batch_size": len(events),
                    "events": events,
                    "timestamp": datetime.now().isoformat(),
                }

    async def _batch_timeout_handler(self, thread_id: str) -> None:
        """Handle batch timeout"""
        try:
            await asyncio.sleep(self.batch_timeout)
            async for _batch_event in self._flush_batches(thread_id):
                # Note: In real implementation, this would need a way to yield
                # back to the main stream. This is a simplified version.
                pass
        except asyncio.CancelledError:
            pass

    async def _analyze_medical_content(
        self, content: str, agent: str, phase: str
    ) -> dict[str, Any]:
        """Analyze content for medical training patterns"""
        analysis = {
            "word_count": len(content.split()),
            "contains_question": "?" in content,
            "contains_assessment": False,
            "requires_response": False,
            "difficulty_level": "intermediate",
            "medical_concepts": [],
        }

        # Simple pattern matching (in production, use NLP)
        content_lower = content.lower()

        # Detect questions/assessments
        question_patterns = ["what", "how", "when", "why", "describe", "explain"]
        analysis["contains_question"] = any(
            pattern in content_lower for pattern in question_patterns
        )

        # Detect if response is required
        if agent == "trainer" and analysis["contains_question"]:
            analysis["requires_response"] = True
        elif agent == "patient" and "any other" in content_lower:
            analysis["requires_response"] = True

        # Detect assessment content
        assessment_patterns = ["diagnosis", "assessment", "plan", "treatment", "score"]
        analysis["contains_assessment"] = any(
            pattern in content_lower for pattern in assessment_patterns
        )

        # Extract medical concepts (simplified)
        medical_terms = [
            "symptoms",
            "diagnosis",
            "treatment",
            "medication",
            "examination",
            "history",
            "vital signs",
            "lab",
            "imaging",
            "differential",
        ]
        analysis["medical_concepts"] = [
            term for term in medical_terms if term in content_lower
        ]

        return analysis

    async def _build_conversation_context(
        self, thread_id: str, agent: str, current_turn: ConversationTurn | None
    ) -> dict[str, Any]:
        """Build conversation context for the event"""
        history = list(self.conversation_history[thread_id])

        context = {
            "conversation_length": len(history),
            "current_turn_messages": 0,
            "last_agent_responses": {},
            "phase_progression": [],
        }

        if current_turn:
            context["current_turn_messages"] = len(
                current_turn.patient_responses
            ) + len(current_turn.trainer_responses)

        # Get last responses from each agent
        for turn in reversed(history[-3:]):  # Last 3 turns
            for response in turn.patient_responses:
                if "patient" not in context["last_agent_responses"]:
                    context["last_agent_responses"]["patient"] = response
            for response in turn.trainer_responses:
                if "trainer" not in context["last_agent_responses"]:
                    context["last_agent_responses"]["trainer"] = response

        # Track phase progression
        context["phase_progression"] = [turn.phase for turn in history[-5:]]

        return context

    def _should_filter_event(self, event: dict[str, Any]) -> bool:
        """Determine if event should be filtered out"""
        event_type = event.get("type", "unknown")
        return event_type in self.filtered_events

    def _get_previous_state(self, thread_id: str) -> dict[str, Any]:
        """Get previous state for comparison"""
        history = list(self.conversation_history[thread_id])

        if history:
            last_turn = history[-1]
            if last_turn.state_updates:
                return last_turn.state_updates[-1]

        return {}

    def _classify_error(self, error_message: str) -> dict[str, Any]:
        """Classify error type and severity"""
        message_lower = error_message.lower()

        if "session not found" in message_lower:
            return {"type": "session_error", "severity": "high", "category": "access"}
        elif "network" in message_lower or "connection" in message_lower:
            return {
                "type": "network_error",
                "severity": "medium",
                "category": "connectivity",
            }
        elif "authentication" in message_lower:
            return {"type": "auth_error", "severity": "high", "category": "security"}
        elif "agent" in message_lower:
            return {
                "type": "agent_error",
                "severity": "medium",
                "category": "processing",
            }
        else:
            return {
                "type": "unknown_error",
                "severity": "medium",
                "category": "general",
            }

    def _generate_recovery_suggestions(
        self,
        error_classification: dict[str, Any],
        recoverable: bool,
        current_turn: ConversationTurn | None,
    ) -> list[str]:
        """Generate context-aware recovery suggestions"""
        suggestions = []

        error_type = error_classification.get("type", "unknown")

        if not recoverable:
            suggestions.extend(
                [
                    "Please refresh the page and start a new session",
                    "Your progress up to this point has been saved",
                    "Contact support if the problem persists",
                ]
            )
        else:
            if error_type == "session_error":
                suggestions.extend(
                    [
                        "Refreshing the page may resolve this issue",
                        "You can continue from where you left off",
                        "Your conversation history is preserved",
                    ]
                )
            elif error_type == "network_error":
                suggestions.extend(
                    [
                        "Check your internet connection",
                        "The system will automatically retry",
                        "Your progress is continuously saved",
                    ]
                )
            elif error_type == "agent_error":
                suggestions.extend(
                    [
                        "Try rephrasing your last message",
                        "The AI will attempt to recover automatically",
                        "You can continue the conversation normally",
                    ]
                )
            else:
                suggestions.extend(
                    [
                        "The system will automatically retry",
                        "Try refreshing if the issue persists",
                    ]
                )

        return suggestions

    def _cleanup_session_resources(self, thread_id: str) -> None:
        """Clean up resources for completed session"""
        # Cancel any pending timers
        if thread_id in self.batch_timers:
            self.batch_timers[thread_id].cancel()
            del self.batch_timers[thread_id]

        # Clear pending batches
        self.pending_batches.pop(thread_id, None)

        # Remove active turn
        self.active_turns.pop(thread_id, None)

        self.logger.info(
            f"Cleaned up stream aggregator resources for thread: {thread_id}"
        )

    def get_session_statistics(self, thread_id: str) -> dict[str, Any]:
        """Get current session statistics"""
        history = list(self.conversation_history[thread_id])
        active_turn = self.active_turns.get(thread_id)

        stats = {
            "thread_id": thread_id,
            "total_turns": len(history),
            "active_turn": active_turn.to_dict() if active_turn else None,
            "pending_batch_size": len(self.pending_batches.get(thread_id, [])),
            "conversation_duration": None,
            "phase_distribution": defaultdict(int),
        }

        if history:
            start_time = history[0].started_at
            end_time = history[-1].completed_at or datetime.now()
            stats["conversation_duration"] = (end_time - start_time).total_seconds()

            for turn in history:
                stats["phase_distribution"][turn.phase] += 1

        return stats
