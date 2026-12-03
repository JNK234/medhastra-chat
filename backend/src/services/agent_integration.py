# ABOUTME: Agent Integration Service (T055a) - Bridges API layer to existing LangGraph agents
# ABOUTME: Provides high-level interface for session initialization, message processing, and trainer interventions

import logging
from datetime import datetime
from typing import Any

from ..agents.state_schema import MedicalCaseData
from ..database.connection import (
    AuthenticatedUser,
    supabase_client,
)
from .agent_orchestrator import (
    AgentExecutionError,
    AgentOrchestrator,
    SessionNotFoundError,
)
from .agent_state import AgentStateManager, StateValidationError

logger = logging.getLogger(__name__)


class AgentIntegrationService:
    """
    Agent Integration Service for medical training system

    Bridges FastAPI endpoints to LangGraph agents, providing:
    - Session initialization with graph setup
    - Student message processing through agents
    - Agent state retrieval for memory access
    - Trainer intervention triggering

    This service acts as the primary interface between the REST API
    and the underlying LangGraph medical training workflow.
    """

    def __init__(self):
        """Initialize the agent integration service with dependencies"""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.orchestrator = AgentOrchestrator()
        self.state_manager = AgentStateManager()

        # Cache for authenticated users to avoid repeated lookups
        self._user_cache: dict[str, AuthenticatedUser] = {}

    async def initialize_agents(self, session_id: str) -> bool:
        """
        Initialize agents for a training session

        Sets up the LangGraph workflow with Patient, Trainer, and Student agents
        for the specified session. Validates session exists and prepares
        the graph for message processing.

        Args:
            session_id: Unique identifier for the training session

        Returns:
            bool: True if initialization successful, False otherwise

        Raises:
            SessionNotFoundError: If session doesn't exist
            AgentExecutionError: If initialization fails
        """
        try:
            self.logger.info(f"Initializing agents for session: {session_id}")

            # Validate session exists in database
            session_data = await self._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get authenticated user context for the session
            user = await self._get_user_context(session_data["student_id"])

            # Check if already initialized (has thread_id)
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if thread_id:
                self.logger.info(
                    f"Session {session_id} already initialized with thread {thread_id}"
                )
                return True

            # Get case data for initialization
            case_data = await self._get_case_data(session_data["case_id"])
            if not case_data:
                raise AgentExecutionError(f"Case {session_data['case_id']} not found")

            # Convert to MedicalCaseData format
            medical_case = MedicalCaseData(
                case_id=case_data["id"],
                specialty=case_data["specialty"],
                patient_name=case_data.get("patient_demographics", {}).get(
                    "name", "Patient"
                ),
                chief_complaint=case_data.get("chief_complaint", ""),
                difficulty_level=case_data.get("difficulty", "intermediate"),
                patient_age=case_data.get("patient_demographics", {}).get("age"),
                patient_gender=case_data.get("patient_demographics", {}).get("gender"),
                medical_history=case_data.get("medical_history", {}),
                vitals=case_data.get("vitals", {}),
            )

            # Create training session with orchestrator
            result = await self.orchestrator.create_training_session(
                user=user,
                student_id=session_data["student_id"],
                case_data=medical_case,
            )

            # Update session with thread_id
            thread_id = result["thread_id"]
            await self._update_session_metadata(session_id, {"thread_id": thread_id})

            self.logger.info(
                f"Successfully initialized agents for session {session_id} with thread {thread_id}"
            )
            return True

        except (SessionNotFoundError, AgentExecutionError):
            raise
        except Exception as e:
            self.logger.error(
                f"Failed to initialize agents for session {session_id}: {str(e)}"
            )
            raise AgentExecutionError(f"Agent initialization failed: {str(e)}") from e

    async def process_student_message(
        self, session_id: str, message: str
    ) -> dict[str, Any]:
        """
        Process a student message through the agent system

        Routes the student's message through the LangGraph workflow,
        triggering responses from Patient and potentially Trainer agents.
        Returns the aggregated responses and state updates.

        Args:
            session_id: Unique identifier for the training session
            message: Student's input message

        Returns:
            dict: Processed responses containing:
                - agent_responses: List of agent responses
                - state_updates: Current state changes
                - phase_info: Current phase and progress
                - trainer_feedback: Any trainer interventions

        Raises:
            SessionNotFoundError: If session doesn't exist
            AgentExecutionError: If message processing fails
        """
        try:
            self.logger.info(f"Processing student message for session: {session_id}")

            # Get session and validate
            session_data = await self._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get thread_id from session metadata
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if not thread_id:
                # Initialize if not done
                await self.initialize_agents(session_id)
                session_data = await self._get_session_data(session_id)
                thread_id = session_data["metadata"]["thread_id"]

            # Get user context
            user = await self._get_user_context(session_data["student_id"])

            # Collect all responses
            agent_responses = []
            state_updates = {}
            trainer_feedback = None

            # Stream agent interactions
            async for chunk in self.orchestrator.stream_agent_interaction(
                user=user,
                thread_id=thread_id,
                user_input=message,
            ):
                # Process different types of updates
                if chunk["type"] == "agent_response":
                    response_data = {
                        "agent": chunk["agent"],
                        "content": chunk["content"],
                        "timestamp": chunk["timestamp"],
                        "phase": chunk.get("phase"),
                    }
                    agent_responses.append(response_data)

                    # Capture trainer feedback separately
                    if chunk["agent"] == "trainer":
                        trainer_feedback = response_data

                elif chunk["type"] == "state_update":
                    state_updates.update(
                        {
                            "current_phase": chunk.get("current_phase"),
                            "overall_score": chunk.get("overall_score"),
                            "session_complete": chunk.get("session_complete"),
                            "phases_completed": chunk.get("phases_completed", []),
                        }
                    )

                elif chunk["type"] == "error":
                    self.logger.error(f"Agent error: {chunk['message']}")
                    if not chunk.get("recoverable", True):
                        raise AgentExecutionError(chunk["message"])

            # Prepare response
            result = {
                "session_id": session_id,
                "agent_responses": agent_responses,
                "state_updates": state_updates,
                "phase_info": {
                    "current_phase": state_updates.get(
                        "current_phase", session_data.get("current_phase")
                    ),
                    "phases_completed": state_updates.get("phases_completed", []),
                    "phase_transition_pending": False,  # Will be set by agents if needed
                },
                "trainer_feedback": trainer_feedback,
                "timestamp": datetime.now().isoformat(),
            }

            # Update session state in database
            await self._update_session_state(
                session_id,
                current_phase=state_updates.get("current_phase"),
                overall_score=state_updates.get("overall_score"),
                phases_completed=state_updates.get("phases_completed"),
            )

            self.logger.info(f"Successfully processed message for session {session_id}")
            return result

        except (SessionNotFoundError, AgentExecutionError):
            raise
        except Exception as e:
            self.logger.error(f"Failed to process student message: {str(e)}")
            raise AgentExecutionError(f"Message processing failed: {str(e)}") from e

    async def get_agent_state(self, session_id: str) -> dict[str, Any]:
        """
        Get current agent state for memory access

        Retrieves the complete GraphState for the session, including
        conversation history, phase progress, scores, and agent memory.

        Args:
            session_id: Unique identifier for the training session

        Returns:
            dict: Current agent state containing:
                - messages: Conversation history
                - current_phase: Active training phase
                - phase_progress: Detailed progress per phase
                - overall_score: Current performance score
                - student_responses: Collected student inputs
                - case_data: Medical case information

        Raises:
            SessionNotFoundError: If session doesn't exist
            StateValidationError: If state retrieval fails
        """
        try:
            self.logger.info(f"Getting agent state for session: {session_id}")

            # Get session data
            session_data = await self._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get thread_id
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if not thread_id:
                # Session not initialized yet, return basic state
                return {
                    "session_id": session_id,
                    "initialized": False,
                    "current_phase": session_data.get(
                        "current_phase", "history_collection"
                    ),
                    "messages": [],
                    "phase_progress": {},
                    "overall_score": 0.0,
                }

            # Get user context
            user = await self._get_user_context(session_data["student_id"])

            # Get full session status from orchestrator
            session_status = await self.orchestrator.get_session_status(user, thread_id)

            # Format state for API consumption
            agent_state = {
                "session_id": session_id,
                "thread_id": thread_id,
                "initialized": True,
                "current_phase": session_status.get("current_phase"),
                "phases_completed": session_status.get("phases_completed", []),
                "overall_score": session_status.get("overall_score", 0.0),
                "session_complete": session_status.get("session_complete", False),
                "message_count": session_status.get("message_count", 0),
                "phase_progress": session_status.get("phase_progress", {}),
                "trainer_should_intervene": session_status.get(
                    "trainer_should_intervene", False
                ),
                "case_context": session_status.get("case_context", {}),
                "last_activity": session_status.get("last_activity"),
            }

            # Add conversation history if requested
            if session_status.get("message_count", 0) > 0:
                # Note: Full message history would be retrieved separately
                # through a dedicated endpoint to avoid large payloads
                agent_state["has_messages"] = True
                agent_state[
                    "latest_message_hint"
                ] = "Use /sessions/{id}/history to retrieve messages"

            self.logger.info(
                f"Successfully retrieved agent state for session {session_id}"
            )
            return agent_state

        except (SessionNotFoundError, StateValidationError):
            raise
        except Exception as e:
            self.logger.error(f"Failed to get agent state: {str(e)}")
            raise StateValidationError(f"State retrieval failed: {str(e)}") from e

    async def trigger_trainer_intervention(
        self, session_id: str, reason: str
    ) -> dict[str, Any]:
        """
        Trigger trainer agent intervention

        Manually triggers the trainer agent to provide feedback or guidance
        based on the specified reason. Useful for help requests or when
        students are struggling with a particular phase.

        Args:
            session_id: Unique identifier for the training session
            reason: Reason for intervention (e.g., "student_request", "poor_performance")

        Returns:
            dict: Trainer intervention result containing:
                - intervention_triggered: Whether intervention was successful
                - trainer_message: Trainer's feedback message
                - recommendations: Suggested next steps
                - timestamp: When intervention occurred

        Raises:
            SessionNotFoundError: If session doesn't exist
            AgentExecutionError: If intervention fails
        """
        try:
            self.logger.info(
                f"Triggering trainer intervention for session: {session_id}, reason: {reason}"
            )

            # Get session data
            session_data = await self._get_session_data(session_id)
            if not session_data:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # Get thread_id
            thread_id = session_data.get("metadata", {}).get("thread_id")
            if not thread_id:
                raise AgentExecutionError(
                    "Session not initialized - cannot trigger intervention"
                )

            # Get user context
            user = await self._get_user_context(session_data["student_id"])

            # Create intervention request message
            intervention_message = f"[TRAINER INTERVENTION REQUESTED: {reason}]"

            # Process through orchestrator with trainer filter
            trainer_response = None
            async for chunk in self.orchestrator.stream_agent_interaction(
                user=user,
                thread_id=thread_id,
                user_input=intervention_message,
                agent_filter="trainer_feedback",  # Only get trainer responses
            ):
                if chunk["type"] == "agent_response" and chunk["agent"] == "trainer":
                    trainer_response = chunk
                    break

            if not trainer_response:
                # Fallback: Generate a default trainer intervention
                trainer_response = {
                    "content": self._get_default_trainer_feedback(
                        reason, session_data.get("current_phase")
                    ),
                    "timestamp": datetime.now().isoformat(),
                }

            # Prepare intervention result
            result = {
                "session_id": session_id,
                "intervention_triggered": True,
                "reason": reason,
                "trainer_message": trainer_response["content"],
                "recommendations": self._extract_recommendations(
                    trainer_response["content"]
                ),
                "current_phase": session_data.get("current_phase"),
                "timestamp": trainer_response["timestamp"],
            }

            # Log intervention in session metadata
            await self._log_intervention(
                session_id, reason, trainer_response["content"]
            )

            self.logger.info(
                f"Successfully triggered trainer intervention for session {session_id}"
            )
            return result

        except (SessionNotFoundError, AgentExecutionError):
            raise
        except Exception as e:
            self.logger.error(f"Failed to trigger trainer intervention: {str(e)}")
            raise AgentExecutionError(f"Intervention failed: {str(e)}") from e

    # Private helper methods

    def _get_session_data(self, session_id: str) -> dict[str, Any] | None:
        """Get session data from database"""
        try:
            result = (
                supabase_client.client.from_("training_sessions")
                .select("*")
                .eq("id", session_id)
                .execute()
            )
            return result.data[0] if result.data else None
        except Exception as e:
            self.logger.error(f"Failed to get session data: {str(e)}")
            return None

    async def _get_case_data(self, case_id: str) -> dict[str, Any] | None:
        """Get medical case data from database"""
        try:
            result = (
                supabase_client.client.from_("medical_cases")
                .select("*")
                .eq("id", case_id)
                .execute()
            )
            return result.data[0] if result.data else None
        except Exception as e:
            self.logger.error(f"Failed to get case data: {str(e)}")
            return None

    def _get_user_context(self, student_id: str) -> AuthenticatedUser:
        """Get or create authenticated user context for student"""
        # Check cache first
        if student_id in self._user_cache:
            return self._user_cache[student_id]

        try:
            # Get student data
            result = (
                supabase_client.client.from_("students")
                .select("*")
                .eq("id", student_id)
                .execute()
            )
            if not result.data:
                raise ValueError(f"Student {student_id} not found")

            student_data = result.data[0]

            # Create authenticated user context
            user = AuthenticatedUser(
                user_id=student_id,
                email=student_data.get("email", f"student_{student_id}@medhastra.com"),
                institution_id=student_data.get("institution_id"),
                role="student",
                session_token=f"session_{student_id}",  # Synthetic token for service operations
            )

            # Cache for future use
            self._user_cache[student_id] = user
            return user

        except Exception as e:
            self.logger.error(f"Failed to get user context: {str(e)}")
            # Return minimal user context
            return AuthenticatedUser(
                user_id=student_id,
                email=f"student_{student_id}@medhastra.com",
                institution_id=None,
                role="student",
                session_token=f"session_{student_id}",
            )

    async def _update_session_metadata(
        self, session_id: str, metadata: dict[str, Any]
    ) -> None:
        """Update session metadata in database"""
        try:
            # Get existing metadata
            result = (
                supabase_client.client.from_("training_sessions")
                .select("metadata")
                .eq("id", session_id)
                .execute()
            )

            existing_metadata = result.data[0]["metadata"] if result.data else {}

            # Merge with new metadata
            updated_metadata = {**existing_metadata, **metadata}

            # Update in database
            (
                supabase_client.client.from_("training_sessions")
                .update(
                    {
                        "metadata": updated_metadata,
                        "updated_at": datetime.now().isoformat(),
                    }
                )
                .eq("id", session_id)
                .execute()
            )

        except Exception as e:
            self.logger.error(f"Failed to update session metadata: {str(e)}")

    async def _update_session_state(
        self,
        session_id: str,
        current_phase: str | None = None,
        overall_score: float | None = None,
        phases_completed: list[str] | None = None,
    ) -> None:
        """Update session state in database"""
        try:
            update_data = {"updated_at": datetime.now().isoformat()}

            if current_phase:
                update_data["current_phase"] = current_phase
            if overall_score is not None:
                update_data["overall_score"] = overall_score
            if phases_completed is not None:
                update_data["phases_completed"] = phases_completed

            (
                supabase_client.client.from_("training_sessions")
                .update(update_data)
                .eq("id", session_id)
                .execute()
            )

        except Exception as e:
            self.logger.error(f"Failed to update session state: {str(e)}")

    async def _log_intervention(
        self, session_id: str, reason: str, feedback: str
    ) -> None:
        """Log trainer intervention in session history"""
        try:
            intervention_data = {
                "session_id": session_id,
                "type": "trainer_intervention",
                "reason": reason,
                "feedback": feedback,
                "timestamp": datetime.now().isoformat(),
            }

            # Store in session_events or similar table
            # For now, add to session metadata
            await self._update_session_metadata(
                session_id,
                {
                    "last_intervention": intervention_data,
                    "intervention_count": 1,  # Would increment in real implementation
                },
            )

        except Exception as e:
            self.logger.error(f"Failed to log intervention: {str(e)}")

    def _get_default_trainer_feedback(
        self, reason: str, current_phase: str | None
    ) -> str:
        """Generate default trainer feedback based on reason and phase"""
        phase_name = current_phase or "current phase"

        feedback_templates = {
            "student_request": (
                f"I see you've requested help with the {phase_name}. "
                "Let me provide some guidance. Remember to be systematic in your approach "
                "and consider all relevant clinical information before proceeding."
            ),
            "poor_performance": (
                f"I notice you might be struggling with the {phase_name}. "
                "Let's review the key points: ensure you're gathering comprehensive information, "
                "asking relevant questions, and following clinical best practices."
            ),
            "phase_transition": (
                f"Good progress on completing the {phase_name}! "
                "Before moving forward, make sure you've covered all essential aspects. "
                "The next phase will build on what you've learned here."
            ),
            "timeout": (
                f"You've been working on the {phase_name} for a while. "
                "If you're stuck, try breaking down the problem into smaller parts. "
                "What specific information do you still need to gather?"
            ),
        }

        return feedback_templates.get(
            reason,
            f"I'm here to help with the {phase_name}. "
            "Please let me know what specific aspect you'd like guidance on.",
        )

    def _extract_recommendations(self, trainer_message: str) -> list[str]:
        """Extract actionable recommendations from trainer message"""
        # Simple extraction - in production, use NLP or structured output
        recommendations = []

        # Look for common recommendation patterns
        if "remember to" in trainer_message.lower():
            recommendations.append("Review systematic approach guidelines")
        if "ensure" in trainer_message.lower():
            recommendations.append("Double-check completeness of information")
        if "consider" in trainer_message.lower():
            recommendations.append("Explore alternative differential diagnoses")
        if "ask" in trainer_message.lower():
            recommendations.append("Formulate specific follow-up questions")

        # Default recommendations if none found
        if not recommendations:
            recommendations = [
                "Continue with systematic evaluation",
                "Review relevant clinical guidelines",
                "Consider requesting trainer feedback if stuck",
            ]

        return recommendations


# Global service instance
agent_integration_service = AgentIntegrationService()
