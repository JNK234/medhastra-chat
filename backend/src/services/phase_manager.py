# ABOUTME: Centralized phase management service for medical training workflow
# ABOUTME: Consolidates phase transition, validation, and scoring logic from multiple agent components

import logging
from dataclasses import dataclass
from typing import Any

from ..agents.state_schema import GraphState, TrainingPhase

logger = logging.getLogger(__name__)


@dataclass
class PhaseValidationResult:
    """Result of phase completion validation"""

    is_complete: bool
    can_advance: bool
    score: float
    requirements_met: dict[str, Any]
    reason: str | None = None
    next_phase: TrainingPhase | None = None


@dataclass
class PhaseTransitionResult:
    """Result of phase transition operation"""

    success: bool
    previous_phase: TrainingPhase
    new_phase: TrainingPhase | None
    message: str
    error: str | None = None


@dataclass
class PhaseRequirements:
    """Phase-specific completion requirements"""

    min_score: float
    required_tasks: list[str]
    min_duration_seconds: int
    min_questions: int | None = None
    min_examinations: int | None = None
    min_differentials: int | None = None
    accuracy_threshold: float | None = None
    safety_check: bool = False


class PhaseManager:
    """
    Centralized phase management service for medical training workflow.

    Consolidates phase transition, validation, and scoring logic that was previously
    distributed across base_agent.py, workflow_graph.py, and phase_tool.py.
    """

    def __init__(self):
        """Initialize the phase manager with medical training requirements"""
        self.name = "PhaseManager"

        # Medical training phase sequence (7 phases as per requirements)
        self.phase_sequence = [
            "history_collection",
            "review_of_systems",
            "physical_examination",
            "differential_diagnosis",
            "lab_work_imaging",
            "assessment",
            "treatment_planning",
        ]

        # Phase-specific completion requirements (extracted from phase_tool.py)
        self.phase_requirements = {
            "history_collection": PhaseRequirements(
                min_score=70.0,
                required_tasks=[
                    "chief_complaint",
                    "history_present_illness",
                    "past_medical_history",
                    "medications",
                    "allergies",
                ],
                min_duration_seconds=300,  # 5 minutes
                min_questions=10,
            ),
            "review_of_systems": PhaseRequirements(
                min_score=70.0,
                required_tasks=["system_review", "symptom_assessment"],
                min_duration_seconds=180,  # 3 minutes
                min_questions=8,
            ),
            "physical_examination": PhaseRequirements(
                min_score=70.0,
                required_tasks=[
                    "vital_signs",
                    "general_appearance",
                    "system_examination",
                ],
                min_duration_seconds=240,  # 4 minutes
                min_examinations=5,
            ),
            "differential_diagnosis": PhaseRequirements(
                min_score=75.0,
                required_tasks=[
                    "problem_list",
                    "differential_diagnosis",
                    "clinical_reasoning",
                ],
                min_duration_seconds=180,  # 3 minutes
                min_differentials=3,
            ),
            "lab_work_imaging": PhaseRequirements(
                min_score=70.0,
                required_tasks=["lab_orders", "imaging_orders", "justification"],
                min_duration_seconds=120,  # 2 minutes
            ),
            "assessment": PhaseRequirements(
                min_score=75.0,
                required_tasks=[
                    "primary_diagnosis",
                    "supporting_evidence",
                    "rule_outs",
                ],
                min_duration_seconds=120,  # 2 minutes
                accuracy_threshold=0.8,
            ),
            "treatment_planning": PhaseRequirements(
                min_score=70.0,
                required_tasks=["treatment_plan", "medication_orders", "follow_up"],
                min_duration_seconds=180,  # 3 minutes
                safety_check=True,
            ),
        }

    def validate_phase_completion(
        self,
        state: GraphState,
        phase_scores: dict[str, float],
        student_metrics: dict[str, Any] | None = None,
    ) -> PhaseValidationResult:
        """
        Validate if current phase meets completion requirements.

        Consolidated from phase_tool.py check_completion() method.

        Args:
            state: Current graph state
            phase_scores: Scores for completed phase tasks
            student_metrics: Additional performance metrics

        Returns:
            Validation result with completion status and details
        """
        try:
            current_phase = state["current_phase"]

            # Validate phase exists
            if current_phase not in self.phase_sequence:
                return PhaseValidationResult(
                    is_complete=False,
                    can_advance=False,
                    score=0.0,
                    requirements_met={},
                    reason=f"Invalid phase: {current_phase}",
                )

            # Get phase requirements
            requirements = self.phase_requirements.get(current_phase)
            if not requirements:
                logger.warning(f"No requirements found for phase {current_phase}")
                requirements = PhaseRequirements(
                    min_score=70.0, required_tasks=[], min_duration_seconds=60
                )

            # Check all requirements
            requirements_met = {}
            all_requirements_passed = True

            # 1. Check minimum score
            avg_score = self._calculate_average_score(phase_scores)
            score_met = avg_score >= requirements.min_score
            requirements_met["minimum_score"] = {
                "required": requirements.min_score,
                "actual": round(avg_score, 1),
                "passed": score_met,
            }
            if not score_met:
                all_requirements_passed = False

            # 2. Check required tasks completion
            tasks_completed = self._check_required_tasks(
                phase_scores, requirements.required_tasks
            )
            requirements_met["required_tasks"] = {
                "required": requirements.required_tasks,
                "completed": list(phase_scores.keys()),
                "passed": tasks_completed,
            }
            if not tasks_completed:
                all_requirements_passed = False

            # 3. Check phase-specific metrics
            if student_metrics:
                specific_checks = self._check_phase_specific_requirements(
                    current_phase, requirements, student_metrics
                )
                requirements_met.update(specific_checks)
                for check in specific_checks.values():
                    if isinstance(check, dict) and not check.get("passed", True):
                        all_requirements_passed = False

            # 4. Check for critical failures
            critical_failure = self._check_critical_failures(
                current_phase, phase_scores, student_metrics
            )
            if critical_failure:
                requirements_met["critical_check"] = {
                    "passed": False,
                    "reason": critical_failure,
                }
                all_requirements_passed = False

            # Determine next phase if advancement is possible
            next_phase = None
            if all_requirements_passed:
                next_phase = self.get_next_phase(current_phase)

            # Generate reason if can't advance
            reason = (
                None
                if all_requirements_passed
                else self._generate_failure_reason(requirements_met, avg_score)
            )

            result = PhaseValidationResult(
                is_complete=all_requirements_passed,
                can_advance=all_requirements_passed,
                score=avg_score,
                requirements_met=requirements_met,
                reason=reason,
                next_phase=next_phase,
            )

            logger.info(
                f"Phase validation for {current_phase}: "
                f"{'PASS' if all_requirements_passed else 'FAIL'} (score: {avg_score:.1f})"
            )

            return result

        except Exception as e:
            logger.error(f"Error validating phase completion: {str(e)}")
            return PhaseValidationResult(
                is_complete=False,
                can_advance=False,
                score=0.0,
                requirements_met={},
                reason=f"Validation error: {str(e)}",
            )

    def can_advance_to_next_phase(self, state: GraphState) -> bool:
        """
        Check if phase transition should occur.

        Extracted from base_agent.should_transition_phase() method.

        Args:
            state: Current graph state

        Returns:
            True if phase should transition
        """
        current_phase_progress = state["phase_progress"].get(state["current_phase"])

        if not current_phase_progress:
            return False

        # Check if enough key points have been covered
        key_points_covered = len(current_phase_progress.get("key_points_covered", []))

        # Simple heuristic: transition if >70% key points covered or trainer approved
        # In production, this would be more sophisticated
        return key_points_covered >= 5 or state.get(  # Minimum key points threshold
            "phase_transition_pending", False
        )

    def get_next_phase(self, current_phase: TrainingPhase) -> TrainingPhase | None:
        """
        Get the next training phase in sequence.

        Consolidated from duplicate methods in base_agent.py and workflow_graph.py.

        Args:
            current_phase: Current training phase

        Returns:
            Next phase or None if at the end
        """
        try:
            current_index = self.phase_sequence.index(current_phase)
            if current_index < len(self.phase_sequence) - 1:
                return self.phase_sequence[current_index + 1]
        except ValueError:
            logger.error(f"Invalid phase: {current_phase}")

        return None

    def calculate_phase_score(
        self, key_points_covered: list[str], missed_points: list[str]
    ) -> float:
        """
        Calculate score for a phase based on coverage.

        Extracted from base_agent.calculate_phase_score() method.

        Args:
            key_points_covered: Points successfully covered
            missed_points: Points that were missed

        Returns:
            Score between 0.0 and 1.0
        """
        total_points = len(key_points_covered) + len(missed_points)
        if total_points == 0:
            return 0.0

        return len(key_points_covered) / total_points

    def transition_to_next_phase(self, state: GraphState) -> PhaseTransitionResult:
        """
        Handle phase transition logic.

        Extracted from workflow_graph._handle_phase_transition() method.

        Args:
            state: Current graph state

        Returns:
            Transition result with updated state information
        """
        try:
            current_phase = state["current_phase"]

            # Mark current phase as completed
            if current_phase not in state["phases_completed"]:
                state["phases_completed"].append(current_phase)

                # Update phase progress
                if current_phase in state["phase_progress"]:
                    state["phase_progress"][current_phase]["completed_at"] = state[
                        "updated_at"
                    ]

            # Get next phase
            next_phase = self.get_next_phase(current_phase)

            if next_phase:
                # Transition to next phase
                state["current_phase"] = next_phase
                state["phase_transition_pending"] = False
                state["trainer_should_intervene"] = False

                # Initialize progress for new phase
                if next_phase not in state["phase_progress"]:
                    state["phase_progress"][next_phase] = {
                        "phase": next_phase,
                        "started_at": state["updated_at"],
                        "completed_at": None,
                        "score": None,
                        "feedback_given": False,
                        "key_points_covered": [],
                        "missed_points": [],
                    }

                message = (
                    f"Phase transition: Moving from {current_phase} to {next_phase}"
                )

                return PhaseTransitionResult(
                    success=True,
                    previous_phase=current_phase,
                    new_phase=next_phase,
                    message=message,
                )

            else:
                # All phases complete
                state["session_complete"] = True
                message = "All training phases completed. Session complete."

                return PhaseTransitionResult(
                    success=True,
                    previous_phase=current_phase,
                    new_phase=None,
                    message=message,
                )

        except Exception as e:
            logger.error(f"Error transitioning phase: {str(e)}")
            return PhaseTransitionResult(
                success=False,
                previous_phase=state["current_phase"],
                new_phase=None,
                message="Phase transition failed",
                error=str(e),
            )

    def get_phase_requirements(self, phase: TrainingPhase) -> PhaseRequirements | None:
        """
        Get requirements for a specific phase.

        Args:
            phase: Training phase

        Returns:
            Phase requirements or None if phase not found
        """
        return self.phase_requirements.get(phase)

    def check_competency_thresholds(
        self, state: GraphState, phase_scores: dict[str, float]
    ) -> dict[str, Any]:
        """
        Check if student meets competency thresholds for current phase.

        Args:
            state: Current graph state
            phase_scores: Task scores for the phase

        Returns:
            Competency check results
        """
        current_phase = state["current_phase"]
        requirements = self.get_phase_requirements(current_phase)

        if not requirements:
            return {"passed": False, "reason": "No requirements found"}

        avg_score = self._calculate_average_score(phase_scores)
        competency_met = avg_score >= requirements.min_score

        return {
            "passed": competency_met,
            "score": avg_score,
            "threshold": requirements.min_score,
            "phase": current_phase,
        }

    # Private helper methods

    def _calculate_average_score(self, phase_scores: dict[str, float]) -> float:
        """Calculate average score from task scores"""
        if not phase_scores:
            return 0.0
        return sum(phase_scores.values()) / len(phase_scores)

    def _check_required_tasks(
        self, phase_scores: dict[str, float], required_tasks: list[str]
    ) -> bool:
        """Check if all required tasks are completed"""
        completed_tasks = set(phase_scores.keys())
        required_set = set(required_tasks)
        return required_set.issubset(completed_tasks)

    def _check_phase_specific_requirements(
        self,
        phase: TrainingPhase,
        requirements: PhaseRequirements,
        metrics: dict[str, Any],
    ) -> dict[str, Any]:
        """Check phase-specific requirements"""
        specific_checks = {}

        # History collection specific
        if phase == "history_collection":
            if requirements.min_questions:
                questions_asked = metrics.get("questions_asked", 0)
                specific_checks["minimum_questions"] = {
                    "required": requirements.min_questions,
                    "actual": questions_asked,
                    "passed": questions_asked >= requirements.min_questions,
                }

        # Physical exam specific
        elif phase == "physical_examination":
            if requirements.min_examinations:
                exams_performed = metrics.get("examinations_performed", 0)
                specific_checks["minimum_examinations"] = {
                    "required": requirements.min_examinations,
                    "actual": exams_performed,
                    "passed": exams_performed >= requirements.min_examinations,
                }

        # Differential diagnosis specific
        elif phase == "differential_diagnosis":
            if requirements.min_differentials:
                differentials = metrics.get("differential_count", 0)
                specific_checks["minimum_differentials"] = {
                    "required": requirements.min_differentials,
                    "actual": differentials,
                    "passed": differentials >= requirements.min_differentials,
                }

        # Assessment specific
        elif phase == "assessment":
            if requirements.accuracy_threshold:
                accuracy = metrics.get("diagnosis_accuracy", 0.0)
                specific_checks["diagnosis_accuracy"] = {
                    "required": requirements.accuracy_threshold,
                    "actual": round(accuracy, 2),
                    "passed": accuracy >= requirements.accuracy_threshold,
                }

        # Treatment planning specific
        elif phase == "treatment_planning":
            if requirements.safety_check:
                safety_passed = metrics.get("safety_check_passed", False)
                specific_checks["safety_check"] = {
                    "required": True,
                    "passed": safety_passed,
                }

        # Duration check (all phases)
        duration = metrics.get("phase_duration_seconds", 0)
        specific_checks["minimum_duration"] = {
            "required": requirements.min_duration_seconds,
            "actual": duration,
            "passed": duration >= requirements.min_duration_seconds,
        }

        return specific_checks

    def _check_critical_failures(
        self,
        phase: TrainingPhase,
        phase_scores: dict[str, float],
        metrics: dict[str, Any] | None,
    ) -> str | None:
        """Check for critical failures that prevent advancement"""
        if not metrics:
            return None

        # Check for patient safety violations
        if metrics.get("safety_violation"):
            return "Patient safety violation detected"

        # Check for critical missed diagnoses
        if phase == "assessment":
            if metrics.get("missed_critical_diagnosis"):
                return "Critical diagnosis missed"

        # Check for dangerous treatment suggestions
        if phase == "treatment_planning":
            if metrics.get("contraindicated_treatment"):
                return "Contraindicated treatment suggested"

        # Check for unprofessional behavior
        if metrics.get("professionalism_violation"):
            return "Professionalism standards not met"

        return None

    def _generate_failure_reason(
        self, requirements_met: dict[str, Any], avg_score: float
    ) -> str:
        """Generate reason for advancement failure"""
        failed_requirements = [
            req
            for req, details in requirements_met.items()
            if isinstance(details, dict) and not details.get("passed", True)
        ]

        if "minimum_score" in failed_requirements:
            return f"Score of {avg_score:.1f} below required minimum"
        elif "required_tasks" in failed_requirements:
            return "Not all required tasks completed"
        elif "critical_check" in failed_requirements:
            return requirements_met["critical_check"]["reason"]
        else:
            return f"Phase requirements not met: {', '.join(failed_requirements)}"
