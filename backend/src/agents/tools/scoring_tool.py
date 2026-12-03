# ABOUTME: Assessment scoring tool for evaluating student responses in medical training
# ABOUTME: Provides NLP-based evaluation against medical education criteria

import logging
import re
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from ...services.assessment_engine import AssessmentEngineError, assessment_engine

logger = logging.getLogger(__name__)


class ScoringInput(BaseModel):
    """Input schema for assessment scoring"""

    session_id: str = Field(..., description="Training session ID")
    student_response: str = Field(..., description="Student's response to evaluate")
    expected_criteria: list[str] = Field(..., description="Evaluation criteria")
    phase: str = Field(..., description="Current training phase")
    max_score: int = Field(default=100, description="Maximum possible score")
    context: dict[str, Any] | None = Field(
        default=None, description="Additional context for scoring"
    )


class AssessmentScoringTool:
    """
    Tool for scoring student responses against medical education criteria.
    Uses NLP techniques and rubric-based evaluation for objective assessment.
    """

    def __init__(self):
        """Initialize the assessment scoring tool"""
        self.name = "score_student_response"
        self.description = (
            "Evaluate and score student medical responses against "
            "educational criteria and learning objectives"
        )

        # Phase-specific scoring weights
        self.phase_weights = {
            "history_taking": {
                "completeness": 0.3,
                "accuracy": 0.25,
                "communication": 0.25,
                "clinical_reasoning": 0.2,
            },
            "physical_exam": {
                "technique": 0.3,
                "thoroughness": 0.3,
                "interpretation": 0.25,
                "safety": 0.15,
            },
            "assessment": {
                "differential_diagnosis": 0.35,
                "clinical_reasoning": 0.35,
                "evidence_based": 0.3,
            },
            "diagnosis": {
                "accuracy": 0.4,
                "justification": 0.35,
                "differential_consideration": 0.25,
            },
            "treatment": {
                "appropriateness": 0.35,
                "safety": 0.3,
                "patient_centered": 0.2,
                "follow_up": 0.15,
            },
            "communication": {
                "clarity": 0.3,
                "empathy": 0.25,
                "professionalism": 0.25,
                "patient_education": 0.2,
            },
        }

    async def calculate_score(
        self,
        session_id: str,
        student_response: str,
        expected_criteria: list[str],
        phase: str,
        max_score: int = 100,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Calculate score for student response using centralized assessment engine.

        Args:
            session_id: Training session ID
            student_response: Student's response text
            expected_criteria: List of evaluation criteria
            phase: Current training phase
            max_score: Maximum possible score
            context: Additional scoring context

        Returns:
            Scoring result with breakdown
        """
        try:
            # Delegate to centralized assessment engine
            case_context = context or {}
            result = await assessment_engine.assess_response(
                student_response=student_response,
                phase=phase,
                case_context=case_context,
                session_id=session_id,
                expected_elements=expected_criteria,
            )

            # Convert assessment result to legacy format for backward compatibility
            legacy_result = {
                "session_id": session_id,
                "phase": phase,
                "score": int(result.overall_score * max_score / 100),
                "max_score": max_score,
                "percentage": result.overall_score,
                "dimension_scores": {
                    dim.value: score for dim, score in result.dimension_scores.items()
                },
                "feedback": result.feedback,
                "strengths": result.strengths,
                "areas_for_improvement": result.improvements,
                "criteria_met": result.competency_met,
                "competency_met": result.competency_met,
                "evaluation_timestamp": result.evaluation_timestamp.isoformat(),
                "llm_cost_estimate": result.llm_cost_estimate,
            }

            logger.info(
                f"Assessed response for session {session_id} in phase {phase}: "
                f"{legacy_result['score']}/{max_score} ({result.overall_score:.1f}%)"
            )

            return legacy_result

        except AssessmentEngineError as e:
            logger.error(f"Assessment engine error: {str(e)}")
            return {
                "error": f"Assessment failed: {str(e)}",
                "score": 0,
                "max_score": max_score,
                "session_id": session_id,
                "phase": phase,
            }
        except Exception as e:
            logger.error(f"Error in scoring tool: {str(e)}")
            return {
                "error": f"Scoring failed: {str(e)}",
                "score": 0,
                "max_score": max_score,
                "session_id": session_id,
                "phase": phase,
            }

    def _normalize_text(self, text: str) -> str:
        """Normalize text for analysis"""
        # Convert to lowercase
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)
        # Remove special characters but keep medical terms
        text = re.sub(r"[^\w\s\-\.]", "", text)
        return text.strip()

    def _score_completeness(
        self, response: str, criteria: list[str], context: dict | None = None
    ) -> float:
        """Score response completeness against criteria"""
        if not criteria:
            return 50.0  # Default middle score if no criteria

        matched_criteria = 0
        for criterion in criteria:
            # Check if key concepts from criterion appear in response
            criterion_words = set(self._normalize_text(criterion).split())
            response_words = set(response.split())

            # Calculate overlap
            overlap = criterion_words.intersection(response_words)
            if len(overlap) >= len(criterion_words) * 0.5:  # 50% match threshold
                matched_criteria += 1

        return (matched_criteria / len(criteria)) * 100

    def _score_accuracy(
        self,
        response: str,
        criteria: list[str],
        phase: str,
        context: dict | None = None,
    ) -> float:
        """Score medical accuracy of response"""
        # Check for critical medical errors (simplified for now)
        critical_errors = [
            "contraindicated",
            "allergic",
            "incorrect dose",
            "wrong diagnosis",
        ]

        for error in critical_errors:
            if error in response:
                return 0.0  # Critical error results in zero accuracy

        # Check for accurate medical terminology
        medical_terms_score = self._check_medical_terminology(response, phase)

        # Check criteria alignment
        criteria_score = self._score_completeness(response, criteria, context)

        return medical_terms_score * 0.6 + criteria_score * 0.4

    def _score_clinical_reasoning(self, response: str, phase: str) -> float:
        """Score clinical reasoning quality"""
        reasoning_indicators = [
            "because",
            "therefore",
            "suggests",
            "indicates",
            "consistent with",
            "rule out",
            "differential",
            "most likely",
            "evidence",
            "based on",
        ]

        indicator_count = sum(1 for ind in reasoning_indicators if ind in response)

        # Check for systematic approach
        systematic_patterns = [
            r"first.*then.*finally",
            r"step \d+",
            r"primary.*secondary",
            r"most likely.*less likely",
        ]

        systematic_score = sum(
            20 for pattern in systematic_patterns if re.search(pattern, response)
        )

        base_score = min(indicator_count * 15, 60)  # Max 60 from indicators
        return min(base_score + systematic_score, 100)

    def _score_communication(self, response: str) -> float:
        """Score communication quality"""
        # Check for patient-friendly language
        medical_jargon = len(re.findall(r"\b[A-Z]{2,}\b", response))  # Acronyms

        # Check for empathy indicators
        empathy_words = [
            "understand",
            "feel",
            "concern",
            "help",
            "support",
            "care",
            "comfort",
            "reassure",
        ]
        empathy_score = sum(10 for word in empathy_words if word in response.lower())

        # Check for clarity (shorter sentences are clearer)
        sentences = response.split(".")
        avg_sentence_length = sum(len(s.split()) for s in sentences) / max(
            len(sentences), 1
        )
        clarity_score = max(0, 100 - avg_sentence_length * 2)  # Penalize long sentences

        # Combine scores
        jargon_penalty = min(medical_jargon * 5, 30)
        return max(0, min(100, clarity_score * 0.5 + empathy_score - jargon_penalty))

    def _score_safety(self, response: str, phase: str) -> float:
        """Score safety considerations"""
        safety_keywords = {
            "history_taking": ["allergy", "contraindication", "adverse", "reaction"],
            "physical_exam": ["consent", "comfort", "privacy", "gentle"],
            "treatment": ["monitor", "side effect", "interaction", "precaution"],
            "default": ["safe", "risk", "caution", "careful"],
        }

        keywords = safety_keywords.get(phase, safety_keywords["default"])
        keyword_count = sum(1 for kw in keywords if kw in response)

        return min(keyword_count * 25, 100)

    def _get_weight_key(self, dimension: str, weights: dict[str, float]) -> str | None:
        """Get the weight key for a dimension"""
        if dimension in weights:
            return dimension
        # Handle aliases
        aliases = {
            "completeness": ["completeness", "thoroughness"],
            "clinical_reasoning": ["clinical_reasoning", "justification"],
            "communication": ["communication", "clarity"],
        }
        for dim, alias_list in aliases.items():
            if dimension == dim:
                for alias in alias_list:
                    if alias in weights:
                        return alias
        return None

    def _get_default_weights(self) -> dict[str, float]:
        """Get default scoring weights"""
        return {
            "completeness": 0.25,
            "accuracy": 0.25,
            "clinical_reasoning": 0.25,
            "communication": 0.25,
        }

    def _check_medical_terminology(self, response: str, phase: str) -> float:
        """Check appropriate use of medical terminology"""
        # Phase-specific medical terms (simplified)
        phase_terms = {
            "history_taking": ["onset", "duration", "severity", "associated"],
            "physical_exam": ["palpation", "auscultation", "inspection", "percussion"],
            "diagnosis": ["differential", "probable", "consistent", "etiology"],
            "treatment": ["indication", "dosage", "frequency", "duration"],
            "default": ["patient", "symptom", "examination", "assessment"],
        }

        terms = phase_terms.get(phase, phase_terms["default"])
        term_count = sum(1 for term in terms if term in response)

        return min(term_count * 20, 100)

    def _generate_feedback(
        self, scores: dict[str, float], criteria: list[str], phase: str
    ) -> str:
        """Generate constructive feedback"""
        feedback_parts = []

        # Overall performance
        avg_score = sum(scores.values()) / max(len(scores), 1)
        if avg_score >= 80:
            feedback_parts.append("Excellent performance in this phase.")
        elif avg_score >= 60:
            feedback_parts.append("Good effort with room for improvement.")
        else:
            feedback_parts.append("This phase needs significant improvement.")

        # Specific dimension feedback
        for dimension, score in scores.items():
            if score < 50:
                feedback_parts.append(
                    f"Focus on improving {dimension.replace('_', ' ')}."
                )

        return " ".join(feedback_parts)

    def _identify_strengths(self, scores: dict[str, float]) -> list[str]:
        """Identify areas of strength"""
        return [
            dimension.replace("_", " ").title()
            for dimension, score in scores.items()
            if score >= 70
        ]

    def _identify_improvements(self, scores: dict[str, float]) -> list[str]:
        """Identify areas needing improvement"""
        return [
            dimension.replace("_", " ").title()
            for dimension, score in scores.items()
            if score < 50
        ]

    def _check_criteria_met(self, response: str, criteria: list[str]) -> list[str]:
        """Check which criteria were met"""
        met_criteria = []
        for criterion in criteria:
            criterion_words = set(self._normalize_text(criterion).split())
            response_words = set(response.split())
            overlap = criterion_words.intersection(response_words)
            if len(overlap) >= len(criterion_words) * 0.5:
                met_criteria.append(criterion)
        return met_criteria

    def run(
        self,
        session_id: str,
        student_response: str,
        expected_criteria: list[str],
        phase: str,
        max_score: int = 100,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Run scoring synchronously.

        Args:
            session_id: Training session ID
            student_response: Student's response
            expected_criteria: Evaluation criteria
            phase: Current phase
            max_score: Maximum score
            context: Additional context

        Returns:
            Scoring result
        """
        return self.calculate_score(
            session_id=session_id,
            student_response=student_response,
            expected_criteria=expected_criteria,
            phase=phase,
            max_score=max_score,
            context=context,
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
            args_schema=ScoringInput,
            return_direct=False,
        )
