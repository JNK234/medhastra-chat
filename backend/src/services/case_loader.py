# ABOUTME: Medical case loading service for agent consumption
# ABOUTME: Centralizes case retrieval and formatting from Supabase for LangGraph agents

import logging
from typing import Any

from ..database.connection import supabase_client

logger = logging.getLogger(__name__)


class CaseLoaderError(Exception):
    """Base exception for case loading operations"""

    pass


class CaseNotFoundError(CaseLoaderError):
    """Raised when a requested case is not found"""

    pass


class CaseLoaderService:
    """
    Service for loading and formatting medical cases for agent consumption.
    Centralizes database interaction logic and provides clean interface for agents.
    """

    def __init__(self):
        """Initialize the case loader service"""
        self.client = supabase_client

    async def load_case(
        self, case_id: str, session_id: str, include_solutions: bool = False
    ) -> dict[str, Any]:
        """
        Load medical case from database with formatted structure.

        Args:
            case_id: ID of the medical case to retrieve
            session_id: Training session ID for logging context
            include_solutions: Whether to include solution data (trainer only)

        Returns:
            Formatted case data for agent consumption

        Raises:
            CaseNotFoundError: If case doesn't exist
            CaseLoaderError: For other loading failures
        """
        try:
            # Retrieve medical case with related data
            case_response = (
                await self.client.client.table("medical_cases")
                .select(
                    """
                *,
                patient_scenarios (
                    *
                ),
                medical_specialties (
                    id,
                    name,
                    description
                )
                """
                )
                .eq("id", case_id)
                .single()
                .execute()
            )

            if not case_response.data:
                logger.error(f"Medical case {case_id} not found")
                raise CaseNotFoundError(f"Medical case {case_id} not found")

            case_data = case_response.data

            # Format case data for agent consumption
            formatted_case = self._format_case_data(case_data, include_solutions)

            # Log successful retrieval
            logger.info(
                f"Retrieved case {case_id} for session {session_id} "
                f"(solutions={'included' if include_solutions else 'excluded'})"
            )

            return formatted_case

        except CaseNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error loading case {case_id}: {str(e)}")
            raise CaseLoaderError(f"Failed to load case: {str(e)}") from e

    def _format_case_data(
        self, case_data: dict[str, Any], include_solutions: bool = False
    ) -> dict[str, Any]:
        """
        Format raw case data for agent consumption.

        Args:
            case_data: Raw case data from database
            include_solutions: Whether to include solution data

        Returns:
            Formatted case data structure
        """
        formatted_case = {
            "case_id": case_data["id"],
            "title": case_data["title"],
            "specialty": case_data["medical_specialties"]["name"],
            "difficulty": case_data["difficulty_level"],
            "patient": self._format_patient_data(case_data.get("patient_scenarios")),
            "clinical_data": {
                "chief_complaint": case_data.get("chief_complaint"),
                "history_present_illness": case_data.get("history_present_illness"),
                "past_medical_history": case_data.get("past_medical_history", {}),
                "medications": case_data.get("medications", []),
                "allergies": case_data.get("allergies", []),
                "social_history": case_data.get("social_history", {}),
                "family_history": case_data.get("family_history", {}),
                "review_of_systems": case_data.get("review_of_systems", {}),
            },
            "physical_exam": case_data.get("physical_exam_findings", {}),
            "diagnostic_data": {
                "lab_results": case_data.get("lab_results", {}),
                "imaging_results": case_data.get("imaging_results", {}),
                "other_diagnostics": case_data.get("other_diagnostics", {}),
            },
            "time_pressure": case_data.get("time_pressure_minutes"),
            "learning_objectives": case_data.get("learning_objectives", []),
        }

        # Add solution data if requested (trainer only)
        if include_solutions:
            formatted_case["solutions"] = {
                "differential_diagnosis": case_data.get("differential_diagnosis", []),
                "final_diagnosis": case_data.get("final_diagnosis"),
                "treatment_plan": case_data.get("treatment_plan", {}),
                "key_findings": case_data.get("key_findings", []),
                "teaching_points": case_data.get("teaching_points", []),
                "common_mistakes": case_data.get("common_mistakes", []),
                "scoring_rubric": case_data.get("scoring_rubric", {}),
            }

        return formatted_case

    def _format_patient_data(self, patient_scenario: dict | None) -> dict[str, Any]:
        """
        Format patient scenario data for agent use.

        Args:
            patient_scenario: Raw patient scenario data from database

        Returns:
            Formatted patient information
        """
        if not patient_scenario:
            return {
                "name": "Unknown Patient",
                "age": 0,
                "gender": "unknown",
                "background": "No patient information available",
            }

        return {
            "name": f"{patient_scenario.get('first_name', '')} {patient_scenario.get('last_name', '')}".strip()
            or "Unknown",
            "age": patient_scenario.get("age", 0),
            "gender": patient_scenario.get("gender", "unknown"),
            "occupation": patient_scenario.get("occupation", "Not specified"),
            "background": patient_scenario.get("background_story", ""),
            "personality_traits": patient_scenario.get("personality_traits", []),
            "communication_style": patient_scenario.get(
                "communication_style", "neutral"
            ),
            "emotional_state": patient_scenario.get("emotional_state", "calm"),
            "hidden_information": patient_scenario.get("hidden_information", {}),
        }

    @staticmethod
    def format_for_graph_state(case_data: dict[str, Any]) -> dict[str, Any]:
        """
        Format case data for GraphState structure.

        Args:
            case_data: Formatted case data from load_case method

        Returns:
            Data formatted for GraphState.case_data field
        """
        return {
            "case_id": case_data.get("case_id"),
            "patient_name": case_data.get("patient", {}).get("name"),
            "chief_complaint": case_data.get("clinical_data", {}).get(
                "chief_complaint"
            ),
            "current_phase": "history_taking",
            "phase_data": case_data.get("clinical_data", {}),
            "time_remaining": (case_data.get("time_pressure", 60) * 60)
            if case_data.get("time_pressure")
            else None,  # Convert to seconds if available
            "objectives": case_data.get("learning_objectives", []),
        }
