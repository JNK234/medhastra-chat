# ABOUTME: Service layer for managing LangGraph state between agents and FastAPI endpoints
# ABOUTME: Handles state persistence, validation, and medical training session lifecycle

import logging
import uuid
from datetime import datetime
from typing import Any

from ..agents.state_schema import GraphState, MedicalCaseData, TrainingPhase
from ..database.connection import (
    AuthenticatedUser,
    get_authenticated_db,
)

logger = logging.getLogger(__name__)


class StateValidationError(Exception):
    """Raised when state validation fails"""

    pass


class AgentStateManager:
    """
    Service for managing LangGraph state lifecycle in medical training sessions

    Responsibilities:
    - State validation and sanitization
    - Session lifecycle management
    - Integration with Supabase persistence
    - Medical training phase validation
    - State transformation for API responses
    """

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def create_session_state(
        self,
        user: AuthenticatedUser,
        student_id: str,
        case_data: MedicalCaseData,
    ) -> dict[str, Any]:
        """
        Create initial GraphState for new medical training session

        Args:
            user: Authenticated user context
            student_id: Student identifier
            case_data: Medical case scenario data

        Returns:
            Session creation result with thread_id and initial state

        Raises:
            StateValidationError: If case data or student validation fails
        """
        try:
            # Generate unique identifiers
            session_id = str(uuid.uuid4())
            thread_id = f"session_{session_id}"

            # Validate student access
            await self._validate_student_access(user, student_id)

            # Validate case data
            await self._validate_case_data(case_data)

            # Create initial GraphState
            initial_state: GraphState = {
                "messages": [],
                "session_id": session_id,
                "student_id": student_id,
                "current_phase": "history_collection",
                "phase_progress": {},
                "phases_completed": [],
                "case_data": case_data,
                "overall_score": 0.0,
                "student_responses": {},
                "trainer_should_intervene": False,
                "phase_transition_pending": False,
                "session_complete": False,
                "error": None,
                "retry_count": 0,
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "session_metadata": {
                    "institution_id": user.institution_id,
                    "created_by": user.user_id,
                    "case_specialty": case_data.get("specialty"),
                    "difficulty_level": case_data.get(
                        "difficulty_level", "intermediate"
                    ),
                },
            }

            # Store session metadata in Supabase for tracking
            async with get_authenticated_db(user.session_token) as (auth_user, conn):
                await conn.execute(
                    """
                    INSERT INTO training_sessions
                    (id, student_id, case_id, institution_id, status, created_by, metadata)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """,
                    session_id,
                    student_id,
                    case_data.get("case_id"),
                    user.institution_id,
                    "active",
                    user.user_id,
                    {"thread_id": thread_id, "initial_phase": "history_collection"},
                )

            self.logger.info(
                f"Created session state: {session_id} for student: {student_id}"
            )

            return {
                "session_id": session_id,
                "thread_id": thread_id,
                "status": "created",
                "current_phase": "history_collection",
                "initial_state": initial_state,
            }

        except Exception as e:
            self.logger.error(f"Failed to create session state: {str(e)}")
            raise StateValidationError(f"Session creation failed: {str(e)}") from e

    async def get_session_state(
        self, user: AuthenticatedUser, thread_id: str
    ) -> dict[str, Any]:
        """
        Retrieve current session state with proper access control

        Args:
            user: Authenticated user context
            thread_id: Thread identifier

        Returns:
            Current session state formatted for API response

        Raises:
            StateValidationError: If session not found or access denied
        """
        try:
            # Extract session_id from thread_id
            session_id = thread_id.replace("session_", "")

            # Verify user access to session
            await self._verify_session_access(user, session_id)

            # Get session from database
            async with get_authenticated_db(user.session_token) as (auth_user, conn):
                session_data = await conn.fetchrow(
                    """
                    SELECT s.*, st.name as student_name, mc.title as case_title
                    FROM training_sessions s
                    JOIN students st ON s.student_id = st.id
                    LEFT JOIN medical_cases mc ON s.case_id = mc.id
                    WHERE s.id = $1
                    """,
                    session_id,
                )

                if not session_data:
                    raise StateValidationError(f"Session {session_id} not found")

            return {
                "session_id": session_id,
                "thread_id": thread_id,
                "student_id": session_data["student_id"],
                "student_name": session_data["student_name"],
                "case_title": session_data["case_title"],
                "status": session_data["status"],
                "created_at": session_data["created_at"].isoformat(),
                "updated_at": session_data["updated_at"].isoformat(),
                "metadata": session_data["metadata"],
            }

        except Exception as e:
            self.logger.error(f"Failed to get session state: {str(e)}")
            raise StateValidationError(f"State retrieval failed: {str(e)}") from e

    async def update_session_progress(
        self,
        user: AuthenticatedUser,
        session_id: str,
        current_phase: TrainingPhase,
        overall_score: float,
        phases_completed: list[TrainingPhase],
    ) -> None:
        """
        Update session progress in database

        Args:
            user: Authenticated user context
            session_id: Session identifier
            current_phase: Current training phase
            overall_score: Current overall score
            phases_completed: List of completed phases
        """
        try:
            await self._verify_session_access(user, session_id)

            async with get_authenticated_db(user.session_token) as (auth_user, conn):
                await conn.execute(
                    """
                    UPDATE training_sessions
                    SET current_phase = $1,
                        overall_score = $2,
                        phases_completed = $3,
                        updated_at = NOW(),
                        status = CASE
                            WHEN $4 >= 7 THEN 'completed'
                            ELSE 'active'
                        END
                    WHERE id = $5
                    """,
                    current_phase,
                    overall_score,
                    phases_completed,
                    len(phases_completed),
                    session_id,
                )

            self.logger.info(
                f"Updated session progress: {session_id}, phase: {current_phase}, score: {overall_score}"
            )

        except Exception as e:
            self.logger.error(f"Failed to update session progress: {str(e)}")
            raise StateValidationError(f"Progress update failed: {str(e)}") from e

    async def validate_state_transition(
        self, current_state: GraphState, proposed_update: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Validate and sanitize state transitions for medical training

        Args:
            current_state: Current GraphState
            proposed_update: Proposed state changes

        Returns:
            Validated and sanitized state update

        Raises:
            StateValidationError: If transition is invalid
        """
        try:
            validated_update = proposed_update.copy()

            # Validate phase transitions
            if "current_phase" in proposed_update:
                new_phase = proposed_update["current_phase"]
                current_phase = current_state.get("current_phase")

                if not self._is_valid_phase_transition(current_phase, new_phase):
                    raise StateValidationError(
                        f"Invalid phase transition: {current_phase} -> {new_phase}"
                    )

            # Validate score ranges
            if "overall_score" in proposed_update:
                score = proposed_update["overall_score"]
                if not isinstance(score, int | float) or not 0 <= score <= 100:
                    raise StateValidationError(f"Invalid score: {score}")
                validated_update["overall_score"] = float(score)

            # Sanitize student responses
            if "student_responses" in proposed_update:
                validated_update["student_responses"] = self._sanitize_responses(
                    proposed_update["student_responses"]
                )

            # Update timestamp
            validated_update["updated_at"] = datetime.now()

            return validated_update

        except Exception as e:
            self.logger.error(f"State validation failed: {str(e)}")
            raise StateValidationError(f"Invalid state transition: {str(e)}") from e

    async def format_state_for_api(self, state: GraphState) -> dict[str, Any]:
        """
        Format GraphState for API consumption, removing sensitive data

        Args:
            state: Current GraphState

        Returns:
            API-safe state representation
        """
        try:
            # Extract safe fields for API
            api_state = {
                "session_id": state.get("session_id"),
                "current_phase": state.get("current_phase"),
                "phases_completed": state.get("phases_completed", []),
                "overall_score": state.get("overall_score", 0.0),
                "session_complete": state.get("session_complete", False),
                "trainer_should_intervene": state.get(
                    "trainer_should_intervene", False
                ),
                "phase_transition_pending": state.get(
                    "phase_transition_pending", False
                ),
                "message_count": len(state.get("messages", [])),
                "last_updated": state.get("updated_at"),
                "phase_progress": {
                    phase: {
                        "started_at": progress.get("started_at"),
                        "completed_at": progress.get("completed_at"),
                        "score": progress.get("score"),
                        "feedback_given": progress.get("feedback_given", False),
                    }
                    for phase, progress in state.get("phase_progress", {}).items()
                },
            }

            # Add case context without sensitive details
            if "case_data" in state:
                case_data = state["case_data"]
                api_state["case_context"] = {
                    "specialty": case_data.get("specialty"),
                    "patient_name": case_data.get("patient_name"),
                    "chief_complaint": case_data.get("chief_complaint"),
                    "difficulty": case_data.get("difficulty_level", "intermediate"),
                }

            return api_state

        except Exception as e:
            self.logger.error(f"Failed to format state for API: {str(e)}")
            raise StateValidationError(f"State formatting failed: {str(e)}") from e

    # Private helper methods

    async def _validate_student_access(
        self, user: AuthenticatedUser, student_id: str
    ) -> None:
        """Validate user can access student data"""
        async with get_authenticated_db(user.session_token) as (auth_user, conn):
            student = await conn.fetchrow(
                "SELECT id, institution_id FROM students WHERE id = $1", student_id
            )

            if not student:
                raise StateValidationError(f"Student {student_id} not found")

            if user.institution_id and student["institution_id"] != user.institution_id:
                raise StateValidationError("Access denied: Different institution")

    async def _validate_case_data(self, case_data: MedicalCaseData) -> None:
        """Validate medical case data completeness"""
        required_fields = [
            "case_id",
            "specialty",
            "patient_name",
            "chief_complaint",
        ]

        missing_fields = [
            field for field in required_fields if not case_data.get(field)
        ]

        if missing_fields:
            raise StateValidationError(
                f"Missing required case fields: {missing_fields}"
            )

    async def _verify_session_access(
        self, user: AuthenticatedUser, session_id: str
    ) -> None:
        """Verify user can access session"""
        async with get_authenticated_db(user.session_token) as (auth_user, conn):
            session = await conn.fetchrow(
                """
                SELECT s.id, s.institution_id, s.student_id
                FROM training_sessions s
                WHERE s.id = $1
                """,
                session_id,
            )

            if not session:
                raise StateValidationError(f"Session {session_id} not found")

            # Institution-level access control
            if user.institution_id and session["institution_id"] != user.institution_id:
                raise StateValidationError("Access denied: Different institution")

    def _is_valid_phase_transition(
        self, current_phase: TrainingPhase | None, new_phase: TrainingPhase
    ) -> bool:
        """Validate medical training phase transition"""
        if not current_phase:
            return new_phase == "history_collection"

        phase_order = [
            "history_collection",
            "review_of_systems",
            "physical_examination",
            "differential_diagnosis",
            "lab_work_imaging",
            "assessment",
            "treatment_planning",
        ]

        try:
            current_idx = phase_order.index(current_phase)
            new_idx = phase_order.index(new_phase)

            # Allow moving forward by one phase or staying in same phase
            return new_idx <= current_idx + 1
        except ValueError:
            return False

    def _sanitize_responses(self, responses: dict[str, Any]) -> dict[str, Any]:
        """Sanitize student responses for safe storage"""
        sanitized = {}

        for phase, response in responses.items():
            if isinstance(response, str):
                # Basic sanitization - remove potentially harmful content
                sanitized[phase] = response[:5000]  # Limit length
            elif isinstance(response, dict):
                sanitized[phase] = {
                    k: str(v)[:1000] if isinstance(v, str) else v
                    for k, v in response.items()
                    if k in ["text", "selections", "confidence", "reasoning"]
                }

        return sanitized
