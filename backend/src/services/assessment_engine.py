# ABOUTME: Assessment engine service for evaluating student medical responses
# ABOUTME: Centralized NLP-based scoring with LLM-as-Judge pattern and multi-dimensional evaluation

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from ..database.connection import supabase_client

logger = logging.getLogger(__name__)


class AssessmentDimension(str, Enum):
    """Assessment scoring dimensions"""

    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CLINICAL_REASONING = "clinical_reasoning"
    COMMUNICATION = "communication"
    TECHNIQUE = "technique"
    SAFETY = "safety"


@dataclass
class AssessmentCriteria:
    """Assessment criteria for a specific phase"""

    phase: str
    dimensions: dict[AssessmentDimension, float]  # dimension -> weight
    required_elements: list[str]
    evaluation_prompt: str
    min_passing_score: float = 70.0


@dataclass
class AssessmentResult:
    """Result of student response assessment"""

    overall_score: float
    dimension_scores: dict[AssessmentDimension, float]
    feedback: str
    strengths: list[str]
    improvements: list[str]
    competency_met: bool
    evaluation_timestamp: datetime
    llm_cost_estimate: float = 0.0


class AssessmentEngineError(Exception):
    """Base exception for assessment engine errors"""

    pass


class AssessmentEngine:
    """
    Centralized assessment engine for evaluating student medical responses.
    Implements LLM-as-Judge pattern with medical education expertise.
    """

    def __init__(self, model_name: str = "gpt-4", temperature: float = 0.2):
        """
        Initialize assessment engine

        Args:
            model_name: LLM model for assessment
            temperature: Temperature for consistent evaluation
        """
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            streaming=False,  # Assessments need complete responses
        )

        # Phase-specific assessment criteria
        self.criteria = self._initialize_assessment_criteria()

        # Cost tracking
        self.total_assessments = 0
        self.total_cost = 0.0

    def _initialize_assessment_criteria(self) -> dict[str, AssessmentCriteria]:
        """Initialize assessment criteria for each training phase"""
        return {
            "history": AssessmentCriteria(
                phase="history",
                dimensions={
                    AssessmentDimension.COMPLETENESS: 0.3,
                    AssessmentDimension.ACCURACY: 0.25,
                    AssessmentDimension.COMMUNICATION: 0.25,
                    AssessmentDimension.CLINICAL_REASONING: 0.2,
                },
                required_elements=[
                    "Chief complaint exploration",
                    "History of present illness",
                    "Past medical history",
                    "Family history",
                    "Social history",
                    "Appropriate follow-up questions",
                ],
                evaluation_prompt="""Evaluate the student's history-taking performance based on:
1. Completeness: Did they gather comprehensive medical history?
2. Accuracy: Were questions medically appropriate and relevant?
3. Communication: Was their approach professional and empathetic?
4. Clinical Reasoning: Did they follow logical diagnostic thinking?""",
            ),
            "review_systems": AssessmentCriteria(
                phase="review_systems",
                dimensions={
                    AssessmentDimension.COMPLETENESS: 0.35,
                    AssessmentDimension.ACCURACY: 0.3,
                    AssessmentDimension.CLINICAL_REASONING: 0.25,
                    AssessmentDimension.COMMUNICATION: 0.1,
                },
                required_elements=[
                    "Systematic organ system review",
                    "Relevant positive/negative findings",
                    "Targeted questioning based on chief complaint",
                ],
                evaluation_prompt="""Evaluate the student's review of systems performance focusing on:
1. Completeness: Systematic coverage of relevant organ systems
2. Accuracy: Medically appropriate questions for the case
3. Clinical Reasoning: Targeted approach based on preliminary assessment""",
            ),
            "physical_exam": AssessmentCriteria(
                phase="physical_exam",
                dimensions={
                    AssessmentDimension.TECHNIQUE: 0.3,
                    AssessmentDimension.COMPLETENESS: 0.25,
                    AssessmentDimension.ACCURACY: 0.25,
                    AssessmentDimension.SAFETY: 0.2,
                },
                required_elements=[
                    "Appropriate examination sequence",
                    "Relevant examination techniques",
                    "Safety considerations",
                    "Documentation of findings",
                ],
                evaluation_prompt="""Evaluate physical examination performance on:
1. Technique: Proper examination methods and sequence
2. Completeness: Thorough assessment of relevant systems
3. Accuracy: Appropriate examination for the clinical scenario
4. Safety: Patient safety and comfort considerations""",
            ),
            "differential": AssessmentCriteria(
                phase="differential",
                dimensions={
                    AssessmentDimension.CLINICAL_REASONING: 0.4,
                    AssessmentDimension.ACCURACY: 0.3,
                    AssessmentDimension.COMPLETENESS: 0.2,
                    AssessmentDimension.COMMUNICATION: 0.1,
                },
                required_elements=[
                    "Primary differential diagnoses",
                    "Evidence-based reasoning",
                    "Risk stratification",
                    "Alternative considerations",
                ],
                evaluation_prompt="""Evaluate differential diagnosis formulation on:
1. Clinical Reasoning: Logical thinking and medical reasoning
2. Accuracy: Medically sound diagnostic considerations
3. Completeness: Comprehensive differential list
4. Communication: Clear explanation of diagnostic thinking""",
            ),
            "lab_orders": AssessmentCriteria(
                phase="lab_orders",
                dimensions={
                    AssessmentDimension.CLINICAL_REASONING: 0.35,
                    AssessmentDimension.ACCURACY: 0.3,
                    AssessmentDimension.SAFETY: 0.25,
                    AssessmentDimension.COMPLETENESS: 0.1,
                },
                required_elements=[
                    "Appropriate test selection",
                    "Cost-effective ordering",
                    "Safety considerations",
                    "Logical sequence of investigations",
                ],
                evaluation_prompt="""Evaluate laboratory and imaging orders on:
1. Clinical Reasoning: Logical test selection based on differentials
2. Accuracy: Medically appropriate investigations
3. Safety: Risk-benefit analysis and patient safety
4. Completeness: Adequate but not excessive testing""",
            ),
            "assessment": AssessmentCriteria(
                phase="assessment",
                dimensions={
                    AssessmentDimension.CLINICAL_REASONING: 0.4,
                    AssessmentDimension.ACCURACY: 0.35,
                    AssessmentDimension.COMMUNICATION: 0.15,
                    AssessmentDimension.COMPLETENESS: 0.1,
                },
                required_elements=[
                    "Primary diagnosis with justification",
                    "Integration of clinical findings",
                    "Risk assessment",
                    "Prognosis considerations",
                ],
                evaluation_prompt="""Evaluate clinical assessment on:
1. Clinical Reasoning: Integration of findings into coherent assessment
2. Accuracy: Medically sound diagnostic conclusions
3. Communication: Clear presentation of assessment
4. Completeness: Comprehensive clinical picture""",
            ),
            "treatment": AssessmentCriteria(
                phase="treatment",
                dimensions={
                    AssessmentDimension.ACCURACY: 0.35,
                    AssessmentDimension.SAFETY: 0.3,
                    AssessmentDimension.CLINICAL_REASONING: 0.25,
                    AssessmentDimension.COMMUNICATION: 0.1,
                },
                required_elements=[
                    "Evidence-based treatment plan",
                    "Patient safety considerations",
                    "Monitoring plan",
                    "Patient education",
                    "Follow-up arrangements",
                ],
                evaluation_prompt="""Evaluate treatment plan on:
1. Accuracy: Evidence-based and medically appropriate
2. Safety: Patient safety and contraindication awareness
3. Clinical Reasoning: Logical treatment approach
4. Communication: Clear plan for patient and team""",
            ),
        }

    async def assess_response(
        self,
        student_response: str,
        phase: str,
        case_context: dict[str, Any],
        session_id: str,
        expected_elements: list[str] | None = None,
    ) -> AssessmentResult:
        """
        Assess student response using LLM-as-Judge pattern

        Args:
            student_response: Student's response to evaluate
            phase: Current training phase
            case_context: Medical case context
            session_id: Training session ID
            expected_elements: Additional expected elements for this specific case

        Returns:
            Detailed assessment result
        """
        try:
            # Get assessment criteria for phase
            if phase not in self.criteria:
                raise AssessmentEngineError(
                    f"No assessment criteria for phase: {phase}"
                )

            criteria = self.criteria[phase]

            # Build assessment prompt
            assessment_prompt = self._build_assessment_prompt(
                student_response, criteria, case_context, expected_elements
            )

            # Generate assessment using LLM
            assessment_response = await self._generate_llm_assessment(assessment_prompt)

            # Parse and structure assessment result
            result = self._parse_assessment_response(assessment_response, criteria)

            # Store assessment in database
            await self._store_assessment_result(session_id, phase, result)

            # Update cost tracking
            self._update_cost_tracking(assessment_response)

            return result

        except Exception as e:
            logger.error(f"Assessment error for session {session_id}: {str(e)}")
            raise AssessmentEngineError(f"Failed to assess response: {str(e)}") from e

    def _build_assessment_prompt(
        self,
        student_response: str,
        criteria: AssessmentCriteria,
        case_context: dict[str, Any],
        expected_elements: list[str] | None = None,
    ) -> str:
        """Build comprehensive assessment prompt for LLM evaluation"""

        elements = criteria.required_elements + (expected_elements or [])

        prompt = f"""You are an expert medical educator evaluating a medical student's performance in the {criteria.phase} phase of clinical training.

CASE CONTEXT:
{self._format_case_context(case_context)}

STUDENT RESPONSE:
{student_response}

EVALUATION CRITERIA:
{criteria.evaluation_prompt}

REQUIRED ELEMENTS:
{chr(10).join(f"- {element}" for element in elements)}

SCORING DIMENSIONS AND WEIGHTS:
{chr(10).join(f"- {dim.value}: {weight*100:.0f}%" for dim, weight in criteria.dimensions.items())}

Please provide a structured evaluation in the following JSON format:
{{
    "overall_score": <0-100>,
    "dimension_scores": {{
        {", ".join(f'"{dim.value}": <0-100>' for dim in criteria.dimensions.keys())}
    }},
    "feedback": "<comprehensive feedback paragraph>",
    "strengths": ["<strength 1>", "<strength 2>", ...],
    "improvements": ["<improvement 1>", "<improvement 2>", ...],
    "competency_met": <true/false>,
    "reasoning": "<brief explanation of overall assessment>"
}}

Focus on:
1. Medical accuracy and safety
2. Clinical reasoning process
3. Completeness relative to training level
4. Professional communication
5. Educational value of feedback"""

        return prompt

    def _format_case_context(self, case_context: dict[str, Any]) -> str:
        """Format case context for assessment prompt"""
        formatted = []

        if "chief_complaint" in case_context:
            formatted.append(f"Chief Complaint: {case_context['chief_complaint']}")

        if "patient_age" in case_context and "patient_gender" in case_context:
            formatted.append(
                f"Patient: {case_context['patient_age']} year old {case_context['patient_gender']}"
            )

        if "specialty" in case_context:
            formatted.append(f"Medical Specialty: {case_context['specialty']}")

        if "case_difficulty" in case_context:
            formatted.append(f"Case Difficulty: {case_context['case_difficulty']}")

        return "\n".join(formatted)

    async def _generate_llm_assessment(self, prompt: str) -> str:
        """Generate assessment using LLM"""
        messages = [
            SystemMessage(
                content="You are an expert medical educator providing objective, constructive assessment of medical students."
            ),
            HumanMessage(content=prompt),
        ]

        response = await self.llm.ainvoke(messages)
        return response.content

    def _parse_assessment_response(
        self, response: str, criteria: AssessmentCriteria
    ) -> AssessmentResult:
        """Parse LLM assessment response into structured result"""
        try:
            import json

            # Extract JSON from response
            start_idx = response.find("{")
            end_idx = response.rfind("}") + 1

            if start_idx == -1 or end_idx == 0:
                raise ValueError("No JSON found in assessment response")

            json_str = response[start_idx:end_idx]
            assessment_data = json.loads(json_str)

            # Validate required fields
            required_fields = [
                "overall_score",
                "dimension_scores",
                "feedback",
                "strengths",
                "improvements",
                "competency_met",
            ]
            for field in required_fields:
                if field not in assessment_data:
                    raise ValueError(f"Missing required field: {field}")

            # Create assessment result
            result = AssessmentResult(
                overall_score=float(assessment_data["overall_score"]),
                dimension_scores={
                    AssessmentDimension(dim): float(score)
                    for dim, score in assessment_data["dimension_scores"].items()
                },
                feedback=assessment_data["feedback"],
                strengths=assessment_data["strengths"],
                improvements=assessment_data["improvements"],
                competency_met=bool(assessment_data["competency_met"]),
                evaluation_timestamp=datetime.now(),
            )

            return result

        except Exception as e:
            logger.error(f"Failed to parse assessment response: {str(e)}")
            # Fallback assessment
            return AssessmentResult(
                overall_score=50.0,
                dimension_scores={dim: 50.0 for dim in criteria.dimensions.keys()},
                feedback=f"Assessment parsing failed: {str(e)}. Please review response manually.",
                strengths=["Response provided"],
                improvements=["Technical assessment error - manual review needed"],
                competency_met=False,
                evaluation_timestamp=datetime.now(),
            )

    async def _store_assessment_result(
        self, session_id: str, phase: str, result: AssessmentResult
    ) -> None:
        """Store assessment result in database"""
        try:
            assessment_data = {
                "session_id": session_id,
                "phase": phase,
                "overall_score": result.overall_score,
                "dimension_scores": {
                    dim.value: score for dim, score in result.dimension_scores.items()
                },
                "feedback": result.feedback,
                "strengths": result.strengths,
                "improvements": result.improvements,
                "competency_met": result.competency_met,
                "evaluation_timestamp": result.evaluation_timestamp.isoformat(),
                "llm_cost_estimate": result.llm_cost_estimate,
            }

            await (
                supabase_client.table("assessment_results")
                .insert(assessment_data)
                .execute()
            )

        except Exception as e:
            logger.error(f"Failed to store assessment result: {str(e)}")
            # Non-blocking error - assessment still succeeds

    def _update_cost_tracking(self, response: str) -> None:
        """Update cost tracking for LLM usage"""
        # Rough estimate based on token count
        # This would be replaced with actual API cost tracking
        estimated_tokens = len(response.split()) * 1.3  # Rough token estimate
        estimated_cost = (estimated_tokens / 1000) * 0.03  # GPT-4 pricing estimate

        self.total_assessments += 1
        self.total_cost += estimated_cost

    def get_phase_criteria(self, phase: str) -> AssessmentCriteria | None:
        """Get assessment criteria for a specific phase"""
        return self.criteria.get(phase)

    def get_cost_summary(self) -> dict[str, float]:
        """Get cost tracking summary"""
        return {
            "total_assessments": self.total_assessments,
            "total_cost": self.total_cost,
            "average_cost_per_assessment": self.total_cost
            / max(1, self.total_assessments),
        }

    async def batch_assess_responses(
        self,
        responses: list[
            tuple[str, str, dict[str, Any], str]
        ],  # (response, phase, context, session_id)
        parallel_limit: int = 3,
    ) -> list[AssessmentResult]:
        """Assess multiple responses in parallel with rate limiting"""
        import asyncio

        semaphore = asyncio.Semaphore(parallel_limit)

        async def assess_with_limit(response_data):
            async with semaphore:
                response, phase, context, session_id = response_data
                return await self.assess_response(response, phase, context, session_id)

        tasks = [assess_with_limit(response_data) for response_data in responses]
        return await asyncio.gather(*tasks, return_exceptions=True)


# Global instance for shared use
assessment_engine = AssessmentEngine()
