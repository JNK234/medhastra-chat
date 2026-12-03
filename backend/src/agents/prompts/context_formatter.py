# ABOUTME: Medical context formatter for agent message history and state
# ABOUTME: Formats conversation history and case data for agent prompts

import logging
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from ..state_schema import GraphState, TrainingPhase

logger = logging.getLogger(__name__)


class MedicalContextFormatter:
    """
    Formats medical training context for agent consumption.
    Handles conversation history, case data, and phase-specific formatting.
    """

    @staticmethod
    def format_conversation_history(
        messages: list[BaseMessage],
        max_messages: int = 20,
        current_phase: str | None = None,
    ) -> str:
        """
        Format conversation history for agent context.

        Args:
            messages: List of messages
            max_messages: Maximum messages to include
            current_phase: Current training phase to filter by

        Returns:
            Formatted conversation history
        """
        formatted_messages = []

        # Filter messages by phase if specified
        filtered_messages = messages
        if current_phase:
            filtered_messages = [
                msg
                for msg in messages
                if msg.additional_kwargs.get("phase") == current_phase
            ]

        # Take last N messages
        recent_messages = filtered_messages[-max_messages:] if filtered_messages else []

        for msg in recent_messages:
            role = MedicalContextFormatter._get_message_role(msg)
            content = msg.content

            # Add metadata if available
            metadata = msg.additional_kwargs
            phase = metadata.get("phase", "")
            agent = metadata.get("agent", "")

            if phase or agent:
                role_label = f"{role} ({agent})" if agent else role
                formatted_messages.append(f"[{phase}] {role_label}: {content}")
            else:
                formatted_messages.append(f"{role}: {content}")

        return (
            "\n".join(formatted_messages)
            if formatted_messages
            else "No conversation history"
        )

    @staticmethod
    def _get_message_role(message: BaseMessage) -> str:
        """Get role label for message"""
        if isinstance(message, HumanMessage):
            return "Student"
        elif isinstance(message, AIMessage):
            # Check metadata for specific agent
            agent = message.additional_kwargs.get("agent", "")
            if agent == "patient":
                return "Patient"
            elif agent == "trainer":
                return "Trainer"
            else:
                return "Assistant"
        elif isinstance(message, SystemMessage):
            return "System"
        else:
            return "Unknown"

    @staticmethod
    def format_case_summary(case_data: dict[str, Any]) -> str:
        """
        Format medical case data into a summary.

        Args:
            case_data: Medical case data

        Returns:
            Formatted case summary
        """
        if not case_data:
            return "No case data available"

        summary_parts = []

        # Patient demographics
        patient_info = (
            f"Patient: {case_data.get('patient_name', 'Unknown')}, "
            f"{case_data.get('age', 'N/A')} yo {case_data.get('gender', 'patient')}"
        )
        summary_parts.append(patient_info)

        # Chief complaint
        if case_data.get("chief_complaint"):
            summary_parts.append(f"CC: {case_data['chief_complaint']}")

        # Relevant history
        if case_data.get("history_of_present_illness"):
            hpi = case_data["history_of_present_illness"]
            # Truncate if too long
            if len(hpi) > 200:
                hpi = hpi[:197] + "..."
            summary_parts.append(f"HPI: {hpi}")

        # Key medical history
        pmh = case_data.get("past_medical_history", [])
        if pmh:
            pmh_text = ", ".join(pmh[:3])  # First 3 conditions
            if len(pmh) > 3:
                pmh_text += f" (+{len(pmh) - 3} more)"
            summary_parts.append(f"PMH: {pmh_text}")

        # Medications
        meds = case_data.get("medications", [])
        if meds:
            meds_text = ", ".join(meds[:3])
            if len(meds) > 3:
                meds_text += f" (+{len(meds) - 3} more)"
            summary_parts.append(f"Meds: {meds_text}")

        # Allergies
        allergies = case_data.get("allergies", [])
        if allergies:
            summary_parts.append(f"Allergies: {', '.join(allergies)}")

        return "\n".join(summary_parts)

    @staticmethod
    def format_phase_context(
        phase: TrainingPhase, phase_progress: dict[str, Any]
    ) -> str:
        """
        Format phase-specific context.

        Args:
            phase: Current training phase
            phase_progress: Phase progress metrics

        Returns:
            Formatted phase context
        """
        phase_descriptions = {
            TrainingPhase.INTRODUCTION: "Initial patient encounter and rapport building",
            TrainingPhase.HISTORY_TAKING: "Gathering patient history and symptoms",
            TrainingPhase.PHYSICAL_EXAM: "Conducting physical examination",
            TrainingPhase.ASSESSMENT: "Clinical assessment and problem identification",
            TrainingPhase.DIAGNOSIS: "Formulating and discussing diagnosis",
            TrainingPhase.TREATMENT: "Planning treatment and management",
            TrainingPhase.CLOSING: "Concluding visit and follow-up planning",
        }

        context_parts = [
            f"Current Phase: {phase.value.replace('_', ' ').title()}",
            f"Description: {phase_descriptions.get(phase, 'Medical training phase')}",
        ]

        # Add progress metrics
        if phase_progress:
            if "completed_tasks" in phase_progress:
                context_parts.append(
                    f"Completed: {len(phase_progress['completed_tasks'])} tasks"
                )
            if "score" in phase_progress:
                context_parts.append(f"Current Score: {phase_progress['score']:.1f}%")
            if "time_in_phase" in phase_progress:
                minutes = phase_progress["time_in_phase"] // 60
                context_parts.append(f"Time in Phase: {minutes} minutes")

        return "\n".join(context_parts)

    @staticmethod
    def format_student_performance(
        student_score: float,
        phase_scores: dict[str, float],
        strengths: list[str],
        improvements: list[str],
    ) -> str:
        """
        Format student performance summary.

        Args:
            student_score: Overall score
            phase_scores: Scores by phase
            strengths: Identified strengths
            improvements: Areas for improvement

        Returns:
            Formatted performance summary
        """
        summary_parts = [f"Overall Performance: {student_score:.1f}%", ""]

        # Phase scores
        if phase_scores:
            summary_parts.append("Phase Scores:")
            for phase, score in phase_scores.items():
                phase_name = phase.replace("_", " ").title()
                summary_parts.append(f"  - {phase_name}: {score:.1f}%")
            summary_parts.append("")

        # Strengths
        if strengths:
            summary_parts.append("Strengths:")
            for strength in strengths:
                summary_parts.append(f"  ✓ {strength}")
            summary_parts.append("")

        # Areas for improvement
        if improvements:
            summary_parts.append("Areas for Improvement:")
            for improvement in improvements:
                summary_parts.append(f"  → {improvement}")

        return "\n".join(summary_parts)

    @staticmethod
    def format_medical_findings(
        physical_exam: dict[str, Any],
        lab_results: dict[str, Any],
        imaging: dict[str, Any],
    ) -> str:
        """
        Format medical findings for agent context.

        Args:
            physical_exam: Physical exam findings
            lab_results: Laboratory results
            imaging: Imaging findings

        Returns:
            Formatted medical findings
        """
        findings_parts = []

        # Physical exam findings
        if physical_exam:
            findings_parts.append("Physical Exam Findings:")
            for system, finding in physical_exam.items():
                findings_parts.append(f"  - {system}: {finding}")
            findings_parts.append("")

        # Lab results
        if lab_results:
            findings_parts.append("Laboratory Results:")
            for test, result in lab_results.items():
                findings_parts.append(f"  - {test}: {result}")
            findings_parts.append("")

        # Imaging
        if imaging:
            findings_parts.append("Imaging Results:")
            for study, finding in imaging.items():
                findings_parts.append(f"  - {study}: {finding}")

        return "\n".join(findings_parts) if findings_parts else "No findings documented"

    @staticmethod
    def format_differential_diagnosis(
        differentials: list[dict[str, Any]], include_reasoning: bool = True
    ) -> str:
        """
        Format differential diagnosis list.

        Args:
            differentials: List of differential diagnoses
            include_reasoning: Whether to include reasoning

        Returns:
            Formatted differential diagnosis
        """
        if not differentials:
            return "No differential diagnoses provided"

        diff_parts = ["Differential Diagnosis:"]

        for i, diff in enumerate(differentials, 1):
            diagnosis = diff.get("diagnosis", "Unknown")
            probability = diff.get("probability", "")
            reasoning = diff.get("reasoning", "")

            line = f"{i}. {diagnosis}"
            if probability:
                line += f" ({probability})"

            diff_parts.append(line)

            if include_reasoning and reasoning:
                diff_parts.append(f"   - {reasoning}")

        return "\n".join(diff_parts)

    @staticmethod
    def format_treatment_plan(treatment_plan: dict[str, Any]) -> str:
        """
        Format treatment plan for agent context.

        Args:
            treatment_plan: Treatment plan details

        Returns:
            Formatted treatment plan
        """
        if not treatment_plan:
            return "No treatment plan specified"

        plan_parts = ["Treatment Plan:"]

        # Medications
        if treatment_plan.get("medications"):
            plan_parts.append("\nMedications:")
            for med in treatment_plan["medications"]:
                if isinstance(med, dict):
                    drug = med.get("drug", "Unknown")
                    dose = med.get("dose", "")
                    frequency = med.get("frequency", "")
                    duration = med.get("duration", "")
                    plan_parts.append(f"  - {drug}: {dose} {frequency} for {duration}")
                else:
                    plan_parts.append(f"  - {med}")

        # Non-pharmacological interventions
        if treatment_plan.get("interventions"):
            plan_parts.append("\nInterventions:")
            for intervention in treatment_plan["interventions"]:
                plan_parts.append(f"  - {intervention}")

        # Monitoring
        if treatment_plan.get("monitoring"):
            plan_parts.append("\nMonitoring:")
            for item in treatment_plan["monitoring"]:
                plan_parts.append(f"  - {item}")

        # Follow-up
        if treatment_plan.get("follow_up"):
            plan_parts.append(f"\nFollow-up: {treatment_plan['follow_up']}")

        return "\n".join(plan_parts)

    @staticmethod
    def format_full_context(state: GraphState) -> str:
        """
        Format complete context from GraphState.

        Args:
            state: Current graph state

        Returns:
            Complete formatted context
        """
        context_parts = []

        # Case summary
        context_parts.append("=== CASE SUMMARY ===")
        context_parts.append(
            MedicalContextFormatter.format_case_summary(state.get("case_data", {}))
        )
        context_parts.append("")

        # Current phase
        context_parts.append("=== CURRENT PHASE ===")
        current_phase = state.get("current_phase")
        if current_phase:
            phase_enum = MedicalContextFormatter._get_phase_enum(current_phase)
            if phase_enum:
                context_parts.append(
                    MedicalContextFormatter.format_phase_context(
                        phase_enum, state.get("phase_progress", {})
                    )
                )
        context_parts.append("")

        # Recent conversation
        context_parts.append("=== RECENT INTERACTION ===")
        context_parts.append(
            MedicalContextFormatter.format_conversation_history(
                state.get("messages", []), max_messages=10, current_phase=current_phase
            )
        )
        context_parts.append("")

        # Student performance
        if state.get("student_score", 0) > 0:
            context_parts.append("=== STUDENT PERFORMANCE ===")
            context_parts.append(
                MedicalContextFormatter.format_student_performance(
                    state.get("student_score", 0),
                    state.get("phase_progress", {}).get("scores", {}),
                    state.get("strengths", []),
                    state.get("improvements", []),
                )
            )

        return "\n".join(context_parts)

    @staticmethod
    def _get_phase_enum(phase_str: str) -> TrainingPhase | None:
        """Convert string to TrainingPhase enum"""
        for phase in TrainingPhase:
            if phase.value == phase_str:
                return phase
        return None
