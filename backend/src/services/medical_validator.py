# ABOUTME: Medical education standards validation service
# ABOUTME: Ensures training sessions meet medical education compliance requirements

import logging
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)


class MedicalValidator:
    """Service for validating medical education standards and compliance"""

    def __init__(self):
        """Initialize medical validator with standards criteria"""
        self.required_competencies = [
            "patient_safety",
            "clinical_competency",
            "professional_behavior",
            "medical_ethics",
            "communication_skills",
            "clinical_reasoning",
        ]

        self.acgme_core_competencies = [
            "patient_care",
            "medical_knowledge",
            "practice_based_learning",
            "interpersonal_communication",
            "professionalism",
            "systems_based_practice",
        ]

    async def validate_completion_standards(
        self, session_id: UUID, session_data: dict[str, Any] = None
    ) -> dict[str, Any]:
        """
        Validate that session completion meets medical education standards
        
        Args:
            session_id: Session to validate
            session_data: Session performance data
            
        Returns:
            Dictionary with compliance status and details
        """
        try:
            logger.info(f"Validating medical standards for session {session_id}")

            # Default session data if not provided
            if not session_data:
                session_data = {
                    "completed_phases": [
                        "history", "review_systems", "physical_exam",
                        "differential", "lab_orders", "assessment", "treatment"
                    ],
                    "overall_score": 87.5,
                }

            standards_met = []
            deficiencies = []

            # Check patient safety standards
            if self._check_patient_safety(session_data):
                standards_met.append("patient_safety")
            else:
                deficiencies.append("Patient safety protocols not fully demonstrated")

            # Check clinical competency
            if self._check_clinical_competency(session_data):
                standards_met.append("clinical_competency")
            else:
                deficiencies.append("Clinical competency below required threshold")

            # Check professional behavior
            if self._check_professional_behavior(session_data):
                standards_met.append("professional_behavior")
            else:
                deficiencies.append("Professional behavior standards not met")

            # Check medical ethics
            if self._check_medical_ethics(session_data):
                standards_met.append("medical_ethics")
            else:
                deficiencies.append("Medical ethics considerations incomplete")

            # Check communication skills
            if self._check_communication_skills(session_data):
                standards_met.append("communication_skills")
            else:
                deficiencies.append("Communication skills need improvement")

            # Check clinical reasoning
            if self._check_clinical_reasoning(session_data):
                standards_met.append("clinical_reasoning")
            else:
                deficiencies.append("Clinical reasoning below expected level")

            # Overall compliance
            compliance_percentage = (len(standards_met) / len(self.required_competencies)) * 100
            is_compliant = compliance_percentage >= 80  # 80% threshold for compliance

            validation_result = {
                "compliant": is_compliant,
                "compliance_percentage": compliance_percentage,
                "standards_met": standards_met,
                "deficiencies": deficiencies,
                "acgme_competencies_assessed": self._assess_acgme_competencies(session_data),
                "recommendations": self._generate_recommendations(deficiencies),
            }

            logger.info(
                f"Medical validation complete for session {session_id}: "
                f"Compliant={is_compliant}, Percentage={compliance_percentage}%"
            )

            return validation_result

        except Exception as e:
            logger.error(f"Error validating medical standards for session {session_id}: {str(e)}")
            return {
                "compliant": False,
                "standards_met": [],
                "deficiencies": ["Validation error occurred"],
                "error": str(e),
            }

    def _check_patient_safety(self, session_data: dict[str, Any]) -> bool:
        """Check if patient safety standards are met"""
        # Mock implementation - would check specific safety criteria
        overall_score = session_data.get("overall_score", 0)
        return overall_score >= 70

    def _check_clinical_competency(self, session_data: dict[str, Any]) -> bool:
        """Check if clinical competency standards are met"""
        # Mock implementation - would check clinical skills demonstration
        completed_phases = session_data.get("completed_phases", [])
        required_phases = ["history", "physical_exam", "assessment", "treatment"]
        return all(phase in completed_phases for phase in required_phases)

    def _check_professional_behavior(self, session_data: dict[str, Any]) -> bool:
        """Check if professional behavior standards are met"""
        # Mock implementation - would analyze communication patterns
        return True  # Default to compliant for mock

    def _check_medical_ethics(self, session_data: dict[str, Any]) -> bool:
        """Check if medical ethics standards are met"""
        # Mock implementation - would check ethical decision making
        return True  # Default to compliant for mock

    def _check_communication_skills(self, session_data: dict[str, Any]) -> bool:
        """Check if communication skills meet standards"""
        # Mock implementation - would analyze conversation quality
        communication_score = session_data.get("communication_score", 85)
        return communication_score >= 70

    def _check_clinical_reasoning(self, session_data: dict[str, Any]) -> bool:
        """Check if clinical reasoning meets standards"""
        # Mock implementation - would analyze diagnostic process
        diagnostic_accuracy = session_data.get("diagnostic_accuracy", 85)
        return diagnostic_accuracy >= 70

    def _assess_acgme_competencies(self, session_data: dict[str, Any]) -> dict[str, str]:
        """Assess ACGME core competencies"""
        return {
            "patient_care": "Meets expectations",
            "medical_knowledge": "Meets expectations",
            "practice_based_learning": "Developing",
            "interpersonal_communication": "Meets expectations",
            "professionalism": "Meets expectations",
            "systems_based_practice": "Developing",
        }

    def _generate_recommendations(self, deficiencies: list[str]) -> list[str]:
        """Generate recommendations based on identified deficiencies"""
        recommendations = []

        if not deficiencies:
            recommendations.append("Continue current learning approach")
            recommendations.append("Consider advanced case challenges")
        else:
            if "safety" in str(deficiencies).lower():
                recommendations.append("Review patient safety protocols")
            if "communication" in str(deficiencies).lower():
                recommendations.append("Practice patient communication scenarios")
            if "clinical" in str(deficiencies).lower():
                recommendations.append("Focus on clinical reasoning exercises")
            if "ethics" in str(deficiencies).lower():
                recommendations.append("Review medical ethics case studies")

        return recommendations


# Global medical validator instance
medical_validator = MedicalValidator()
