# ABOUTME: Phase completion checker tool for medical training workflow
# ABOUTME: Validates competency requirements before allowing phase advancement

import logging
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ...services.phase_manager import PhaseManager

logger = logging.getLogger(__name__)


class PhaseCompletionInput(BaseModel):
    """Input schema for phase completion checking"""

    session_id: str = Field(..., description="Training session ID")
    current_phase: str = Field(..., description="Current training phase")
    phase_scores: dict[str, float] = Field(
        ..., description="Scores for completed phase tasks"
    )
    minimum_score: float = Field(
        default=70.0, description="Minimum score required for phase completion"
    )
    student_metrics: dict[str, Any] | None = Field(
        default=None, description="Additional student performance metrics"
    )


class PhaseCompletionTool:
    """
    Tool for checking if a training phase is complete and student can advance.
    Validates competency requirements and learning objectives.
    """

    def __init__(self):
        """Initialize the phase completion tool using PhaseManager service"""
        self.name = "check_phase_completion"
        self.description = (
            "Check if current training phase is complete and student "
            "meets requirements to advance to next phase"
        )

        # Initialize PhaseManager service for centralized logic
        self.phase_manager = PhaseManager()

    def check_completion(
        self,
        session_id: str,
        current_phase: str,
        phase_scores: dict[str, float],
        minimum_score: float = 70.0,
        student_metrics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Check if phase completion requirements are met using PhaseManager service.

        Args:
            session_id: Training session ID
            current_phase: Current training phase
            phase_scores: Scores for phase tasks
            minimum_score: Minimum required score
            student_metrics: Additional performance metrics

        Returns:
            Completion status and details
        """
        try:
            # Create a minimal GraphState for PhaseManager compatibility
            # In real usage, this would come from the actual workflow state
            mock_state = {
                "current_phase": current_phase,
                "session_id": session_id,
            }

            # Use PhaseManager service for validation
            validation_result = self.phase_manager.validate_phase_completion(
                mock_state, phase_scores, student_metrics
            )

            # Convert PhaseValidationResult to tool-compatible format
            result = {
                "session_id": session_id,
                "phase": current_phase,
                "is_complete": validation_result.is_complete,
                "can_advance": validation_result.can_advance,
                "average_score": round(validation_result.score, 1),
                "requirements_met": validation_result.requirements_met,
                "recommendation": self._generate_recommendation_from_result(
                    validation_result
                ),
                "next_phase": validation_result.next_phase,
            }

            # Add reason if present
            if validation_result.reason:
                result["reason"] = validation_result.reason

            logger.info(
                f"Phase completion check for session {session_id}, phase {current_phase}: "
                f"{'PASS' if validation_result.can_advance else 'FAIL'} "
                f"(score: {validation_result.score:.1f})"
            )

            return result

        except Exception as e:
            logger.error(f"Error checking phase completion: {str(e)}")
            return {
                "session_id": session_id,
                "phase": current_phase,
                "is_complete": False,
                "can_advance": False,
                "error": f"Completion check failed: {str(e)}",
            }

    def _generate_recommendation_from_result(self, validation_result) -> str:
        """Generate recommendation from PhaseValidationResult"""
        if validation_result.can_advance:
            if validation_result.score >= 90:
                return "Excellent performance. Ready to advance."
            elif validation_result.score >= 80:
                return "Good performance. Proceed to next phase."
            else:
                return "Adequate performance. Consider review before advancing."
        else:
            return validation_result.reason or "Phase requirements not met."

    def run(
        self,
        session_id: str,
        current_phase: str,
        phase_scores: dict[str, float],
        minimum_score: float = 70.0,
        student_metrics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Run phase completion check synchronously.

        Args:
            session_id: Training session ID
            current_phase: Current phase
            phase_scores: Task scores
            minimum_score: Minimum required score
            student_metrics: Additional metrics

        Returns:
            Completion check result
        """
        return self.check_completion(
            session_id=session_id,
            current_phase=current_phase,
            phase_scores=phase_scores,
            minimum_score=minimum_score,
            student_metrics=student_metrics,
        )

    def as_langchain_tool(self) -> StructuredTool:
        """
        Convert to LangChain StructuredTool.

        Returns:
            LangChain tool for use in agents
        """
        return StructuredTool(
            name=self.name,
            description=self.description,
            func=self.run,
            args_schema=PhaseCompletionInput,
            return_direct=False,
        )
