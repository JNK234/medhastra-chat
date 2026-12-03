# ABOUTME: Session management service for medical training sessions - TDD implementation T051
# ABOUTME: Manages training session lifecycle, phase transitions, and scoring for AI agent interactions

import logging
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from ..database.connection import supabase_client
from ..models.training_session import TrainingSession, TrainingPhase
from ..schemas.errors import (
    PhaseValidationException,
    SessionStateException,
)

# Import for agent orchestration (will be mocked in tests)
try:
    from ..agents.orchestrator import AgentOrchestrator
except ImportError:
    # Create a placeholder for testing
    class AgentOrchestrator:
        def __init__(self, *args, **kwargs):
            pass


logger = logging.getLogger(__name__)


class SessionService:
    """Service for managing medical training sessions and phase transitions"""

    def __init__(self):
        """Initialize session service with Supabase client"""
        self.supabase = supabase_client

    async def create_session(
        self, student_id: UUID, case_id: UUID, config: dict
    ) -> TrainingSession:
        """
        Create new training session for student and case

        Args:
            student_id: UUID of the student
            case_id: UUID of the medical case
            config: Session configuration including type, difficulty, etc.

        Returns:
            TrainingSession: Created session object

        Raises:
            ValueError: If case not found or invalid parameters
            SessionStateException: If active session already exists
        """
        try:
            logger.info(f"Creating session for student {student_id}, case {case_id}")

            # Validate case exists
            case_result = (
                self.supabase.service_client.from_("medical_cases")
                .select("id, title, specialty_id, difficulty_level")
                .eq("id", str(case_id))
                .execute()
            )

            if not case_result.data:
                logger.warning(f"Case not found: {case_id}")
                raise ValueError("Case not found")

            # Check for existing active session
            existing_session_result = (
                self.supabase.service_client.from_("training_sessions")
                .select("id, student_id, case_id, is_completed")
                .eq("student_id", str(student_id))
                .eq("case_id", str(case_id))
                .eq("is_completed", False)
                .execute()
            )

            if existing_session_result.data:
                logger.warning(
                    f"Active session already exists for student {student_id}, case {case_id}"
                )
                raise SessionStateException(
                    error_code="ACTIVE_SESSION_EXISTS",
                    message="Active session already exists",
                    technical_message=f"Student {student_id} already has active session for case {case_id}",
                    user_message="You already have an active session for this case. Please complete it before starting a new one.",
                    session_id=UUID(existing_session_result.data[0]["id"]),
                    current_state="active",
                    attempted_operation="create_session",
                    state_conflicts=["active_session_exists"],
                )

            # Create new session
            session_id = uuid4()
            session_data = {
                "id": str(session_id),
                "student_id": str(student_id),
                "case_id": str(case_id),
                "session_type": config.get("session_type", "practice"),
                "current_phase": TrainingPhase.HISTORY.value,  # Start with history phase
                "phase_progress": {},
                "started_at": datetime.utcnow().isoformat(),
                "session_state": {},
                "student_responses": [],
                "agent_interactions": [],
                "is_completed": False,
            }

            insert_result = (
                self.supabase.service_client.from_("training_sessions")
                .insert(session_data)
                .execute()
            )

            if not insert_result.data:
                raise SessionStateException(
                    error_code="SESSION_CREATION_FAILED",
                    message="Failed to create session",
                    technical_message="Database insert failed for training session",
                    user_message="Unable to create training session. Please try again.",
                    session_id=session_id,
                    current_state="creating",
                    attempted_operation="create_session",
                )

            # Initialize agent orchestrator for the session
            # Note: AgentOrchestrator will be used in future phase integration
            _ = AgentOrchestrator(session_id=session_id, case_data=case_result.data[0])

            # Create TrainingSession object from the data
            created_session = TrainingSession(
                id=session_id,
                student_id=student_id,
                case_id=case_id,
                session_type=config.get("session_type", "practice"),
                current_phase=TrainingPhase.HISTORY,
                phase_progress={},
                started_at=datetime.utcnow(),
                is_completed=False,
                session_state={},
                student_responses=[],
                agent_interactions=[],
            )

            logger.info(f"Successfully created session {session_id}")
            return created_session

        except (ValueError, SessionStateException):
            raise
        except Exception as e:
            logger.error(f"Failed to create session: {str(e)}")
            raise SessionStateException(
                error_code="SESSION_CREATION_ERROR",
                message="Session creation failed",
                technical_message=f"Unexpected error during session creation: {str(e)}",
                user_message="Unable to create training session. Please try again.",
                session_id=uuid4(),
                current_state="error",
                attempted_operation="create_session",
            )

    async def get_session(self, session_id: UUID) -> TrainingSession:
        """
        Retrieve training session by ID

        Args:
            session_id: UUID of the session

        Returns:
            TrainingSession: Session object

        Raises:
            ValueError: If session not found
        """
        try:
            logger.info(f"Retrieving session {session_id}")

            result = (
                self.supabase.service_client.from_("training_sessions")
                .select("*")
                .eq("id", str(session_id))
                .execute()
            )

            if not result.data:
                logger.warning(f"Session not found: {session_id}")
                raise ValueError("Session not found")

            session_data = result.data[0]

            # Convert to TrainingSession object
            session = TrainingSession(
                id=UUID(session_data["id"]),
                student_id=UUID(session_data["student_id"]),
                case_id=UUID(session_data["case_id"]),
                session_type=session_data.get("session_type", "practice"),
                current_phase=TrainingPhase(session_data["current_phase"]),
                phase_progress=session_data.get("phase_progress", {}),
                started_at=datetime.fromisoformat(session_data["started_at"]),
                completed_at=datetime.fromisoformat(session_data["completed_at"])
                if session_data.get("completed_at")
                else None,
                total_duration=session_data.get("total_duration"),
                session_state=session_data.get("session_state", {}),
                student_responses=session_data.get("student_responses", []),
                agent_interactions=session_data.get("agent_interactions", []),
                final_score=session_data.get("final_score"),
                is_completed=session_data["is_completed"],
            )

            logger.info(f"Successfully retrieved session {session_id}")
            return session

        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Failed to retrieve session {session_id}: {str(e)}")
            raise ValueError(f"Failed to retrieve session: {str(e)}")

    async def update_phase(
        self, session_id: UUID, new_phase: TrainingPhase
    ) -> TrainingSession:
        """
        Update session phase with validation

        Args:
            session_id: UUID of the session
            new_phase: New phase to transition to

        Returns:
            TrainingSession: Updated session object

        Raises:
            ValueError: If session not found
            PhaseValidationException: If phase transition is invalid
        """
        try:
            logger.info(f"Updating session {session_id} to phase {new_phase}")

            # Get current session
            current_session = await self.get_session(session_id)

            # Validate phase transition
            if not self.validate_phase_transition(
                current_session.current_phase, new_phase
            ):
                raise PhaseValidationException(
                    error_code="INVALID_PHASE_TRANSITION",
                    message="Invalid phase transition",
                    technical_message=f"Cannot transition from {current_session.current_phase} to {new_phase}",
                    current_phase=current_session.current_phase,
                    attempted_phase=new_phase,
                    missing_requirements=["Complete current phase requirements"],
                    session_id=session_id,
                )

            # Update session in database
            update_data = {
                "current_phase": new_phase.value,
                "updated_at": datetime.utcnow().isoformat(),
            }

            result = (
                self.supabase.service_client.from_("training_sessions")
                .update(update_data)
                .eq("id", str(session_id))
                .execute()
            )

            if not result.data:
                raise SessionStateException(
                    error_code="SESSION_UPDATE_FAILED",
                    message="Failed to update session phase",
                    technical_message="Database update failed",
                    user_message="Unable to update session. Please try again.",
                    session_id=session_id,
                    current_state=current_session.current_phase,
                    attempted_operation="update_phase",
                )

            # Return updated session
            updated_session = await self.get_session(session_id)
            logger.info(
                f"Successfully updated session {session_id} to phase {new_phase}"
            )
            return updated_session

        except (ValueError, PhaseValidationException, SessionStateException):
            raise
        except Exception as e:
            logger.error(f"Failed to update session {session_id}: {str(e)}")
            raise SessionStateException(
                error_code="SESSION_UPDATE_ERROR",
                message="Session update failed",
                technical_message=f"Unexpected error during phase update: {str(e)}",
                user_message="Unable to update session. Please try again.",
                session_id=session_id,
                current_state="unknown",
                attempted_operation="update_phase",
            )

    def validate_phase_transition(
        self, current_phase: TrainingPhase, next_phase: TrainingPhase
    ) -> bool:
        """
        Validate if phase transition is allowed

        Args:
            current_phase: Current training phase
            next_phase: Desired next phase

        Returns:
            bool: True if transition is valid, False otherwise
        """
        # Define valid phase transitions based on medical training workflow
        valid_transitions = {
            TrainingPhase.HISTORY: [TrainingPhase.REVIEW_SYSTEMS],
            TrainingPhase.REVIEW_SYSTEMS: [TrainingPhase.PHYSICAL_EXAM],
            TrainingPhase.PHYSICAL_EXAM: [TrainingPhase.DIFFERENTIAL],
            TrainingPhase.DIFFERENTIAL: [TrainingPhase.LAB_ORDERS],
            TrainingPhase.LAB_ORDERS: [TrainingPhase.ASSESSMENT],
            TrainingPhase.ASSESSMENT: [TrainingPhase.TREATMENT],
            TrainingPhase.TREATMENT: [],  # End phase
        }

        # Allow same phase (no transition)
        if current_phase == next_phase:
            return True

        # Check if transition is in valid transitions
        allowed_next_phases = valid_transitions.get(current_phase, [])
        return next_phase in allowed_next_phases

    async def get_session_history(self, session_id: UUID) -> list[dict[str, Any]]:
        """
        Get conversation history for session

        Args:
            session_id: UUID of the session

        Returns:
            list[dict]: List of conversation messages

        Raises:
            ValueError: If session not found
        """
        try:
            logger.info(f"Retrieving history for session {session_id}")

            # Get messages from session_messages table ordered by timestamp
            result = (
                self.supabase.service_client.from_("session_messages")
                .select("*")
                .eq("session_id", str(session_id))
                .order("timestamp", desc=False)
                .execute()
            )

            history = result.data or []
            logger.info(f"Retrieved {len(history)} messages for session {session_id}")
            return history

        except Exception as e:
            logger.error(
                f"Failed to retrieve history for session {session_id}: {str(e)}"
            )
            # Return empty list instead of raising exception for graceful handling
            return []

    async def calculate_session_score(self, session_id: UUID) -> dict[str, Any]:
        """
        Calculate session score based on phase progress

        Args:
            session_id: UUID of the session

        Returns:
            dict: Score calculation results with overall_score, phase_scores, completed_phases

        Raises:
            ValueError: If session not found
        """
        try:
            logger.info(f"Calculating score for session {session_id}")

            # Get session data
            session = await self.get_session(session_id)

            phase_progress = session.phase_progress or {}
            phase_scores = {}
            total_score = 0.0
            completed_phases = 0

            # Calculate scores from phase progress
            for phase, progress in phase_progress.items():
                if isinstance(progress, dict) and "score" in progress:
                    phase_score = progress["score"]
                    phase_scores[phase] = phase_score
                    total_score += phase_score

                    if progress.get("completed", False):
                        completed_phases += 1

            # Calculate overall score (average of completed phases)
            overall_score = total_score / len(phase_scores) if phase_scores else 0.0

            score_result = {
                "overall_score": overall_score,
                "phase_scores": phase_scores,
                "completed_phases": completed_phases,
                "total_phases": len(phase_progress),
                "session_id": str(session_id),
            }

            logger.info(f"Calculated score for session {session_id}: {overall_score}")
            return score_result

        except ValueError:
            raise
        except Exception as e:
            logger.error(
                f"Failed to calculate score for session {session_id}: {str(e)}"
            )
            # Return default score structure for graceful handling
            return {
                "overall_score": 0.0,
                "phase_scores": {},
                "completed_phases": 0,
                "total_phases": 0,
                "session_id": str(session_id),
            }

    async def complete_session(self, session_id: UUID) -> bool:
        """
        Mark a session as completed and finalize all session data
        
        Args:
            session_id: Training session UUID
            
        Returns:
            bool: True if successfully completed, False otherwise
        """
        try:
            logger.info(f"Completing session {session_id}")

            # Get the session
            session = await self.get_session(session_id)

            # Check if already completed
            if session.is_completed:
                logger.warning(f"Session {session_id} is already completed")
                return False

            # Update session status
            session.is_completed = True
            session.completed_at = datetime.utcnow()

            # Store updated session
            self.sessions[session_id] = session

            logger.info(f"Successfully completed session {session_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to complete session {session_id}: {str(e)}")
            return False


# Global session service instance
session_service = SessionService()
