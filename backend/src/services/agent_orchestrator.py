# ABOUTME: Main orchestrator service bridging LangGraph agents with FastAPI REST API
# ABOUTME: Manages medical training session lifecycle, agent coordination, and streaming

import logging
from collections.abc import AsyncGenerator
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from langchain_core.messages import HumanMessage, SystemMessage

from ..agents.state_schema import GraphState, MedicalCaseData
from ..agents.workflow_graph import MedicalTrainingGraph
from ..database.connection import AuthenticatedUser, get_authenticated_db
from ..config import is_pilot_mode
from .agent_state import AgentStateManager, StateValidationError
from .checkpoint_adapter import CheckpointFactory

logger = logging.getLogger(__name__)


class SessionNotFoundError(Exception):
    """Raised when training session is not found"""

    pass


class AgentExecutionError(Exception):
    """Raised when agent execution fails"""

    pass


class AgentOrchestrator:
    """
    Main orchestrator service for medical training agent system

    Responsibilities:
    - Coordinate Patient, Student, and Trainer agents
    - Manage training session lifecycle
    - Bridge LangGraph with FastAPI endpoints
    - Handle streaming responses and state persistence
    - Provide error recovery and retry mechanisms
    """

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self.state_manager = AgentStateManager()
        self._graph_cache: dict[str, MedicalTrainingGraph] = {}

    async def create_training_session(
        self,
        user: AuthenticatedUser,
        student_id: str,
        case_data: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Create a new medical training session with LangGraph state

        Args:
            user: Authenticated user context
            student_id: Student identifier
            case_data: Medical case scenario data

        Returns:
            Session creation result with thread_id and status

        Raises:
            StateValidationError: If validation fails
            HTTPException: If session creation fails
        """
        try:
            self.logger.info(f"Creating training session for student: {student_id}")

            # Validate and convert case data
            validated_case = MedicalCaseData(**case_data)

            # Create initial session state
            session_result = await self.state_manager.create_session_state(
                user, student_id, validated_case
            )

            # Get or create graph with checkpoint adapter
            graph = await self._get_graph_for_user(user)

            # Initialize LangGraph state with checkpoint
            thread_id = session_result["thread_id"]
            config = {"configurable": {"thread_id": thread_id}}

            initial_state = session_result["initial_state"]

            # Add welcome message to start the conversation
            welcome_message = SystemMessage(
                content=self._get_welcome_message(validated_case),
                additional_kwargs={
                    "agent": "system",
                    "phase": "history_collection",
                    "timestamp": datetime.now().isoformat(),
                },
            )
            initial_state["messages"] = [welcome_message]

            # Store initial state in LangGraph
            await graph.graph.ainvoke(initial_state, config=config)

            self.logger.info(f"Training session created successfully: {thread_id}")

            return {
                "session_id": session_result["session_id"],
                "thread_id": thread_id,
                "status": "created",
                "current_phase": "history_collection",
                "welcome_message": welcome_message.content,
                "case_context": {
                    "specialty": validated_case.get("specialty"),
                    "patient_name": validated_case.get("patient_name"),
                    "chief_complaint": validated_case.get("chief_complaint"),
                },
            }

        except StateValidationError as e:
            self.logger.error(f"Session creation validation failed: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e)) from e
        except Exception as e:
            self.logger.error(f"Failed to create training session: {str(e)}")
            raise HTTPException(
                status_code=500, detail=f"Session creation failed: {str(e)}"
            ) from e

    async def stream_agent_interaction(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        user_input: str,
        agent_filter: str | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Stream agent interactions for real-time medical training

        Args:
            user: Authenticated user context
            thread_id: Thread identifier for session
            user_input: Student's input message
            agent_filter: Optional filter for specific agent responses

        Yields:
            Streaming updates from agent execution

        Raises:
            SessionNotFoundError: If session not found
            AgentExecutionError: If agent execution fails
        """
        try:
            self.logger.info(
                f"Starting agent interaction stream for thread: {thread_id}"
            )

            # Get graph with user context
            graph = await self._get_graph_for_user(user)
            config = {"configurable": {"thread_id": thread_id}}

            # Verify session exists and user has access
            await self._verify_session_access(user, thread_id)

            # Get current state
            current_state = await graph.graph.aget_state(config)
            if not current_state.values:
                raise SessionNotFoundError(f"Session {thread_id} not found")

            # Validate and sanitize user input
            sanitized_input = self._sanitize_user_input(user_input)

            # Create student message
            student_message = HumanMessage(
                content=sanitized_input,
                additional_kwargs={
                    "agent": "student",
                    "phase": current_state.values.get(
                        "current_phase", "history_collection"
                    ),
                    "timestamp": datetime.now().isoformat(),
                    "student_id": current_state.values.get("student_id"),
                },
            )

            # Prepare state update
            state_update = {
                "messages": [student_message],
                "updated_at": datetime.now(),
            }

            # Stream the graph execution
            async for chunk in graph.astream(
                state_update,
                config=config,
                stream_mode="updates",  # Get detailed node updates
            ):
                # Process each node update
                for node_name, node_update in chunk.items():
                    # Filter agents if requested
                    if agent_filter and node_name != agent_filter:
                        continue

                    # Yield agent responses
                    if "messages" in node_update and node_update["messages"]:
                        latest_message = node_update["messages"][-1]

                        yield {
                            "type": "agent_response",
                            "node": node_name,
                            "agent": latest_message.additional_kwargs.get(
                                "agent", node_name
                            ),
                            "content": latest_message.content,
                            "phase": node_update.get("current_phase", "unknown"),
                            "timestamp": datetime.now().isoformat(),
                            "metadata": {
                                "session_complete": node_update.get(
                                    "session_complete", False
                                ),
                                "phase_transition": node_update.get(
                                    "phase_transition_pending", False
                                ),
                                "trainer_intervention": node_update.get(
                                    "trainer_should_intervene", False
                                ),
                                "current_score": node_update.get("overall_score", 0.0),
                            },
                        }

                    # Yield state changes
                    if any(
                        key in node_update
                        for key in [
                            "current_phase",
                            "overall_score",
                            "session_complete",
                            "phases_completed",
                        ]
                    ):
                        yield {
                            "type": "state_update",
                            "node": node_name,
                            "current_phase": node_update.get("current_phase"),
                            "overall_score": node_update.get("overall_score", 0.0),
                            "session_complete": node_update.get(
                                "session_complete", False
                            ),
                            "phases_completed": node_update.get("phases_completed", []),
                            "timestamp": datetime.now().isoformat(),
                        }

                        # Update session progress in database
                        if node_update.get("current_phase"):
                            session_id = thread_id.replace("session_", "")
                            await self.state_manager.update_session_progress(
                                user,
                                session_id,
                                node_update["current_phase"],
                                node_update.get("overall_score", 0.0),
                                node_update.get("phases_completed", []),
                            )

                    # Yield error states
                    if "error" in node_update and node_update["error"]:
                        yield {
                            "type": "error",
                            "node": node_name,
                            "message": node_update["error"],
                            "timestamp": datetime.now().isoformat(),
                            "recoverable": True,  # Most agent errors are recoverable
                        }

            self.logger.info(
                f"Agent interaction stream completed for thread: {thread_id}"
            )

        except SessionNotFoundError as e:
            self.logger.error(f"Session not found: {str(e)}")
            yield {
                "type": "error",
                "message": str(e),
                "timestamp": datetime.now().isoformat(),
                "recoverable": False,
            }
        except Exception as e:
            self.logger.error(f"Agent interaction failed: {str(e)}")
            yield {
                "type": "error",
                "message": f"Agent execution failed: {str(e)}",
                "timestamp": datetime.now().isoformat(),
                "recoverable": True,
            }

    async def get_session_status(
        self, user: AuthenticatedUser, thread_id: str
    ) -> dict[str, Any]:
        """
        Get current session status and state

        Args:
            user: Authenticated user context
            thread_id: Thread identifier

        Returns:
            Current session status and progress

        Raises:
            SessionNotFoundError: If session not found
        """
        try:
            # Get session from database
            session_state = await self.state_manager.get_session_state(user, thread_id)

            # Get LangGraph state
            graph = await self._get_graph_for_user(user)
            config = {"configurable": {"thread_id": thread_id}}

            current_state = await graph.graph.aget_state(config)
            if not current_state.values:
                raise SessionNotFoundError(f"Session {thread_id} not found in graph")

            # Format comprehensive status
            api_state = await self.state_manager.format_state_for_api(
                current_state.values
            )

            return {
                **session_state,
                **api_state,
                "graph_checkpoint_id": current_state.config.get("configurable", {}).get(
                    "checkpoint_id"
                ),
                "last_activity": current_state.values.get("updated_at"),
            }

        except StateValidationError as e:
            self.logger.error(f"Session status retrieval failed: {str(e)}")
            raise SessionNotFoundError(str(e)) from e
        except Exception as e:
            self.logger.error(f"Failed to get session status: {str(e)}")
            raise SessionNotFoundError(f"Status retrieval failed: {str(e)}") from e

    async def complete_session(
        self, user: AuthenticatedUser, thread_id: str
    ) -> dict[str, Any]:
        """
        Complete training session and generate final assessment

        Args:
            user: Authenticated user context
            thread_id: Thread identifier

        Returns:
            Final session results and assessment
        """
        try:
            self.logger.info(f"Completing training session: {thread_id}")

            # Get final state
            graph = await self._get_graph_for_user(user)
            config = {"configurable": {"thread_id": thread_id}}

            final_state = await graph.graph.aget_state(config)
            if not final_state.values:
                raise SessionNotFoundError(f"Session {thread_id} not found")

            # Ensure session is marked complete
            if not final_state.values.get("session_complete", False):
                # Force completion
                completion_update = {
                    "session_complete": True,
                    "updated_at": datetime.now(),
                }
                await graph.graph.aupdate_state(config, completion_update)
                final_state = await graph.graph.aget_state(config)

            # Extract final results
            state_values = final_state.values
            session_id = thread_id.replace("session_", "")

            # Update database with final status
            async with get_authenticated_db(user.session_token) as (auth_user, conn):
                await conn.execute(
                    """
                    UPDATE training_sessions
                    SET status = 'completed',
                        completed_at = NOW(),
                        final_score = $1,
                        phases_completed = $2,
                        updated_at = NOW()
                    WHERE id = $3
                    """,
                    state_values.get("overall_score", 0.0),
                    state_values.get("phases_completed", []),
                    session_id,
                )

            # Generate final assessment
            final_assessment = {
                "session_id": session_id,
                "thread_id": thread_id,
                "status": "completed",
                "overall_score": state_values.get("overall_score", 0.0),
                "phases_completed": state_values.get("phases_completed", []),
                "total_phases": 7,
                "completion_percentage": (
                    len(state_values.get("phases_completed", [])) / 7
                )
                * 100,
                "total_messages": len(state_values.get("messages", [])),
                "session_duration": self._calculate_session_duration(state_values),
                "phase_breakdown": state_values.get("phase_progress", {}),
                "completed_at": datetime.now().isoformat(),
            }

            self.logger.info(f"Training session completed: {thread_id}")
            return final_assessment

        except Exception as e:
            self.logger.error(f"Failed to complete session: {str(e)}")
            raise HTTPException(
                status_code=500, detail=f"Session completion failed: {str(e)}"
            ) from e

    async def retry_failed_interaction(
        self,
        user: AuthenticatedUser,
        thread_id: str,
        retry_count: int = 0,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Retry failed agent interaction with exponential backoff

        Args:
            user: Authenticated user context
            thread_id: Thread identifier
            retry_count: Current retry attempt

        Yields:
            Retry attempt results
        """
        max_retries = 3
        if retry_count >= max_retries:
            yield {
                "type": "error",
                "message": "Maximum retry attempts exceeded",
                "timestamp": datetime.now().isoformat(),
                "recoverable": False,
            }
            return

        try:
            # Get current state and last message
            graph = await self._get_graph_for_user(user)
            config = {"configurable": {"thread_id": thread_id}}

            current_state = await graph.graph.aget_state(config)
            if not current_state.values:
                raise SessionNotFoundError(f"Session {thread_id} not found")

            messages = current_state.values.get("messages", [])
            if not messages:
                yield {
                    "type": "error",
                    "message": "No messages to retry",
                    "timestamp": datetime.now().isoformat(),
                    "recoverable": False,
                }
                return

            # Get last user message
            last_user_message = None
            for msg in reversed(messages):
                if msg.additional_kwargs.get("agent") == "student":
                    last_user_message = msg.content
                    break

            if not last_user_message:
                yield {
                    "type": "error",
                    "message": "No user message found to retry",
                    "timestamp": datetime.now().isoformat(),
                    "recoverable": False,
                }
                return

            yield {
                "type": "retry_attempt",
                "attempt": retry_count + 1,
                "max_attempts": max_retries,
                "timestamp": datetime.now().isoformat(),
            }

            # Retry the interaction
            async for chunk in self.stream_agent_interaction(
                user, thread_id, last_user_message
            ):
                yield chunk

        except Exception as e:
            self.logger.error(f"Retry attempt {retry_count + 1} failed: {str(e)}")
            # Attempt exponential backoff retry
            if retry_count < max_retries - 1:
                import asyncio

                delay = (2**retry_count) * 1.0  # 1s, 2s, 4s delays
                await asyncio.sleep(delay)

                async for chunk in self.retry_failed_interaction(
                    user, thread_id, retry_count + 1
                ):
                    yield chunk
            else:
                yield {
                    "type": "error",
                    "message": f"Final retry attempt failed: {str(e)}",
                    "timestamp": datetime.now().isoformat(),
                    "recoverable": False,
                }

    # Private helper methods

    async def _get_graph_for_user(
        self, user: AuthenticatedUser
    ) -> MedicalTrainingGraph:
        """Get or create LangGraph with user-specific checkpoint adapter"""
        cache_key = f"{user.user_id}:{user.institution_id}"

        if cache_key not in self._graph_cache:
            # Create new graph with Supabase checkpointing
            graph = MedicalTrainingGraph()

            # Replace memory saver with Supabase adapter
            checkpoint_adapter = CheckpointFactory.create_supabase_adapter(user)
            graph.memory = checkpoint_adapter

            # Rebuild graph with new checkpointer
            graph.graph = graph._build_graph()

            # Cache the graph
            self._graph_cache[cache_key] = graph

        return self._graph_cache[cache_key]

    async def _verify_session_access(
        self, user: AuthenticatedUser, thread_id: str
    ) -> None:
        """Verify user can access the session"""
        session_id = thread_id.replace("session_", "")

        async with get_authenticated_db(user.session_token) as (auth_user, conn):
            session = await conn.fetchrow(
                """
                SELECT id, institution_id
                FROM training_sessions
                WHERE id = $1
                """,
                session_id,
            )

            if not session:
                raise SessionNotFoundError(f"Session {session_id} not found")

            # In pilot mode, bypass institution checks
            if not is_pilot_mode() and user.institution_id and session["institution_id"] != user.institution_id:
                raise SessionNotFoundError("Access denied: Different institution")

    def _sanitize_user_input(self, user_input: str) -> str:
        """Sanitize user input for safe processing"""
        # Basic sanitization
        sanitized = user_input.strip()

        # Limit length
        if len(sanitized) > 5000:
            sanitized = sanitized[:5000]

        # Remove potentially harmful content
        # In production, add more sophisticated sanitization

        return sanitized

    def _get_welcome_message(self, case_data: MedicalCaseData) -> str:
        """Generate welcome message for training session"""
        return (
            f"Welcome to your medical training session!\n\n"
            f"**Case Overview:**\n"
            f"- Specialty: {case_data.get('specialty', 'General Medicine')}\n"
            f"- Patient: {case_data.get('patient_name', 'Patient')}\n"
            f"- Chief Complaint: {case_data.get('chief_complaint', 'Not specified')}\n\n"
            f"**Instructions:**\n"
            f"You are now in the **History Collection** phase. Begin by gathering the patient's medical history. "
            f"Ask relevant questions to understand their symptoms, timeline, and relevant background information.\n\n"
            f"The AI patient will respond to your questions. Take your time to gather comprehensive information "
            f"before moving to the next phase. Your trainer will provide guidance when needed.\n\n"
            f"**Ready to begin?** Ask your first question to start collecting the patient's history."
        )

    def _calculate_session_duration(self, state_values: GraphState) -> str | None:
        """Calculate session duration from timestamps"""
        try:
            created_at = state_values.get("created_at")
            updated_at = state_values.get("updated_at")

            if created_at and updated_at:
                if isinstance(created_at, str):
                    created_at = datetime.fromisoformat(
                        created_at.replace("Z", "+00:00")
                    )
                if isinstance(updated_at, str):
                    updated_at = datetime.fromisoformat(
                        updated_at.replace("Z", "+00:00")
                    )

                duration = updated_at - created_at

                hours, remainder = divmod(duration.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)

                if duration.days > 0:
                    return f"{duration.days}d {hours}h {minutes}m"
                elif hours > 0:
                    return f"{hours}h {minutes}m"
                else:
                    return f"{minutes}m {seconds}s"
        except Exception as e:
            self.logger.warning(f"Failed to calculate session duration: {str(e)}")

        return None
