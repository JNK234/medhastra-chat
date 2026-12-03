# ABOUTME: Medical case management and recommendation service
# ABOUTME: Provides case recommendations based on student performance and learning needs

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from langchain_core.messages import HumanMessage, SystemMessage

from ..agents.base_agent import create_llm
from ..config import is_pilot_mode
from ..models.medical_case import DifficultyLevel

logger = logging.getLogger(__name__)


class CaseServiceError(Exception):
    """Base exception for case service errors"""
    pass


@dataclass
class CaseListItem:
    """Case item for list responses"""
    id: UUID
    title: str
    description: str
    specialty_id: UUID
    specialty_name: str
    difficulty_level: DifficultyLevel
    estimated_duration_minutes: int
    learning_objectives: list[str]
    patient_demographics: dict[str, Any]
    chief_complaint: str
    is_completed: bool
    completion_rate: float
    created_at: datetime


@dataclass
class CasesResult:
    """Result container for case listing operations"""
    cases: list[CaseListItem]
    total_count: int


@dataclass
class CaseScenario:
    """Case scenario for training phases"""
    phase: str
    scenario_text: str
    expected_responses: list[str]
    hints: list[str]
    metadata: dict[str, Any]


@dataclass
class RecommendedCase:
    """Recommended case with reasoning"""
    id: UUID
    title: str
    specialty_name: str
    difficulty_level: DifficultyLevel
    recommendation_reason: str
    confidence_score: float
    estimated_duration_minutes: int
    learning_objectives: list[str]


class CaseService:
    """Service for managing medical cases and providing recommendations"""

    def __init__(self):
        """Initialize case service with mock case database"""
        # Create mock specialty IDs
        self.specialty_ids = {
            "Cardiology": uuid4(),
            "Emergency Medicine": uuid4(),
            "Pediatrics": uuid4(),
            "Endocrinology": uuid4(),
        }

        self.cases = {
            "next-case-1": {
                "case_id": "next-case-1",
                "title": "Intermediate Cardiology Case",
                "specialty": "Cardiology",
                "difficulty": "intermediate",
                "estimated_duration": 45,
                "learning_objectives": [
                    "Advanced ECG interpretation",
                    "Cardiac medication management",
                    "Risk stratification",
                ],
                "prerequisites": ["Basic cardiology knowledge", "ECG fundamentals"],
            },
            "next-case-2": {
                "case_id": "next-case-2",
                "title": "Emergency Medicine Scenario",
                "specialty": "Emergency Medicine",
                "difficulty": "intermediate",
                "estimated_duration": 30,
                "learning_objectives": [
                    "Triage decision making",
                    "Time-critical interventions",
                    "Resource management",
                ],
                "prerequisites": ["Basic emergency protocols", "ABCDE assessment"],
            },
            "next-case-3": {
                "case_id": "next-case-3",
                "title": "Pediatric Assessment Challenge",
                "specialty": "Pediatrics",
                "difficulty": "intermediate",
                "estimated_duration": 35,
                "learning_objectives": [
                    "Age-appropriate examination",
                    "Pediatric vital signs interpretation",
                    "Parent communication",
                ],
                "prerequisites": ["Pediatric basics", "Growth and development"],
            },
            "next-case-4": {
                "case_id": "next-case-4",
                "title": "Complex Diabetes Management",
                "specialty": "Endocrinology",
                "difficulty": "advanced",
                "estimated_duration": 40,
                "learning_objectives": [
                    "Insulin regimen optimization",
                    "Complication screening",
                    "Patient education strategies",
                ],
                "prerequisites": ["Diabetes fundamentals", "Pharmacology"],
            },
        }

        self._llm = None

    async def list_cases(
        self,
        access_token: str,
        specialty_filter: str | None = None,
        difficulty_filter: DifficultyLevel | None = None,
        completion_status: bool | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> CasesResult:
        """
        List medical cases with filtering and pagination

        Args:
            access_token: JWT access token for authorization
            specialty_filter: Filter by specialty name (partial match)
            difficulty_filter: Filter by difficulty level
            completion_status: Filter by completion status
            limit: Maximum number of cases to return
            offset: Number of cases to skip for pagination

        Returns:
            CasesResult with filtered cases and total count
        """
        # In pilot mode, use mock data
        if is_pilot_mode():
            from .mock_data import get_mock_cases
            mock_cases = get_mock_cases()

            # Apply filters
            filtered = mock_cases
            if specialty_filter:
                filtered = [c for c in filtered if specialty_filter.lower() in c["specialty_name"].lower()]
            if difficulty_filter:
                filtered = [c for c in filtered if c["difficulty_level"] == difficulty_filter.value]

            # Apply pagination
            total = len(filtered)
            paginated = filtered[offset:offset + limit]

            # Convert to CaseListItem
            case_items = []
            for case in paginated:
                case_items.append(CaseListItem(
                    id=case["id"],
                    title=case["title"],
                    description=case["description"],
                    specialty_id=case["specialty_id"],
                    specialty_name=case["specialty_name"],
                    difficulty_level=DifficultyLevel(case["difficulty_level"]),
                    estimated_duration_minutes=case["estimated_duration_minutes"],
                    learning_objectives=case["learning_objectives"],
                    patient_demographics=case["patient_demographics"],
                    chief_complaint=case["chief_complaint"],
                    is_completed=case["is_completed"],
                    completion_rate=case["completion_rate"],
                    created_at=case["created_at"]
                ))

            return CasesResult(
                cases=case_items,
                total_count=total
            )

        try:
            logger.info(f"Listing cases with filters: specialty={specialty_filter}, difficulty={difficulty_filter}")

            # Convert internal case data to CaseListItem objects
            case_items = []
            for case_id, case_data in self.cases.items():
                # Apply specialty filter
                if specialty_filter and specialty_filter.lower() not in case_data["specialty"].lower():
                    continue

                # Apply difficulty filter
                if difficulty_filter and case_data["difficulty"] != difficulty_filter.value:
                    continue

                # Create CaseListItem
                case_item = CaseListItem(
                    id=uuid4(),  # Generate UUID for case
                    title=case_data["title"],
                    description=f"A comprehensive {case_data['difficulty']} case in {case_data['specialty']}",
                    specialty_id=self.specialty_ids[case_data["specialty"]],
                    specialty_name=case_data["specialty"],
                    difficulty_level=DifficultyLevel(case_data["difficulty"]),
                    estimated_duration_minutes=case_data["estimated_duration"],
                    learning_objectives=case_data["learning_objectives"],
                    patient_demographics={"age": 45, "gender": "male"},  # Mock demographics
                    chief_complaint="Patient presents with concerning symptoms",
                    is_completed=completion_status if completion_status is not None else False,
                    completion_rate=0.75,  # Mock completion rate
                    created_at=datetime.utcnow(),
                )
                case_items.append(case_item)

            # Apply pagination
            total_count = len(case_items)
            paginated_cases = case_items[offset:offset + limit]

            logger.info(f"Returning {len(paginated_cases)} cases out of {total_count} total")

            return CasesResult(
                cases=paginated_cases,
                total_count=total_count
            )

        except Exception as e:
            logger.error(f"Error listing cases: {str(e)}")
            raise CaseServiceError(f"Failed to list cases: {str(e)}")

    async def get_case_details(self, case_id: UUID, access_token: str) -> CaseListItem:
        """
        Get detailed information about a specific case
        
        Args:
            case_id: Case identifier
            access_token: JWT access token for authorization
            
        Returns:
            CaseListItem with detailed case information
        """
        try:
            logger.info(f"Getting case details for {case_id}")

            # Find the case (for now, just return the first case as a mock)
            if not self.cases:
                raise CaseServiceError(f"Case {case_id} not found")

            # Get first case as mock (in real implementation, would lookup by ID)
            case_data = list(self.cases.values())[0]

            case_item = CaseListItem(
                id=case_id,
                title=case_data["title"],
                description=f"Detailed view of {case_data['title']} - A comprehensive medical training case",
                specialty_id=self.specialty_ids[case_data["specialty"]],
                specialty_name=case_data["specialty"],
                difficulty_level=DifficultyLevel(case_data["difficulty"]),
                estimated_duration_minutes=case_data["estimated_duration"],
                learning_objectives=case_data["learning_objectives"],
                patient_demographics={"age": 45, "gender": "male", "occupation": "Teacher"},
                chief_complaint="Patient presents with acute onset symptoms requiring immediate assessment",
                is_completed=False,
                completion_rate=0.78,
                created_at=datetime.utcnow(),
            )

            logger.info(f"Successfully retrieved case details: {case_item.title}")
            return case_item

        except Exception as e:
            logger.error(f"Error getting case details for {case_id}: {str(e)}")
            raise CaseServiceError(f"Failed to get case details: {str(e)}")

    async def get_case_scenarios(self, case_id: UUID, access_token: str) -> list[CaseScenario]:
        """
        Get training scenarios for different phases of a medical case
        
        Args:
            case_id: Case identifier
            access_token: JWT access token for authorization
            
        Returns:
            List of CaseScenario objects for different training phases
        """
        try:
            logger.info(f"Getting case scenarios for {case_id}")

            # Mock scenarios for different training phases
            scenarios = [
                CaseScenario(
                    phase="history_collection",
                    scenario_text="Patient presents to the emergency department with acute chest pain. They appear distressed and are clutching their chest. Vital signs show elevated heart rate and blood pressure.",
                    expected_responses=[
                        "Ask about onset and duration of chest pain",
                        "Inquire about pain quality and radiation",
                        "Ask about associated symptoms (nausea, sweating, SOB)",
                        "Review cardiac risk factors and family history"
                    ],
                    hints=[
                        "Consider STEMI vs NSTEMI presentation",
                        "Don't forget to ask about previous cardiac events",
                        "Pain radiation patterns can help with diagnosis"
                    ],
                    metadata={
                        "difficulty": "intermediate",
                        "estimated_time_minutes": 15,
                        "key_learning_points": ["Chest pain evaluation", "Cardiac history taking"]
                    }
                ),
                CaseScenario(
                    phase="physical_examination",
                    scenario_text="After taking the history, you proceed with physical examination. The patient is cooperative but appears anxious and diaphoretic.",
                    expected_responses=[
                        "Perform focused cardiac examination",
                        "Check peripheral pulses and circulation",
                        "Assess lung sounds for complications",
                        "Look for signs of heart failure"
                    ],
                    hints=[
                        "Listen carefully for murmurs or gallops",
                        "Check for jugular venous distension",
                        "Don't forget to examine extremities for edema"
                    ],
                    metadata={
                        "difficulty": "intermediate",
                        "estimated_time_minutes": 10,
                        "key_learning_points": ["Cardiac physical exam", "Emergency assessment"]
                    }
                ),
                CaseScenario(
                    phase="diagnostic_reasoning",
                    scenario_text="Based on your history and physical examination, you now need to formulate your differential diagnosis and plan appropriate investigations.",
                    expected_responses=[
                        "Consider acute coronary syndrome (STEMI/NSTEMI)",
                        "Rule out aortic dissection",
                        "Consider pulmonary embolism",
                        "Order ECG and cardiac enzymes immediately"
                    ],
                    hints=[
                        "Time is muscle in cardiac events",
                        "ECG is the most important initial test",
                        "Consider age, risk factors, and presentation"
                    ],
                    metadata={
                        "difficulty": "intermediate",
                        "estimated_time_minutes": 20,
                        "key_learning_points": ["Differential diagnosis", "Clinical decision making"]
                    }
                )
            ]

            logger.info(f"Successfully retrieved {len(scenarios)} scenarios for case {case_id}")
            return scenarios

        except Exception as e:
            logger.error(f"Error getting case scenarios for {case_id}: {str(e)}")
            raise CaseServiceError(f"Failed to get case scenarios: {str(e)}")

    async def get_recommended_cases(
        self, session_id: UUID, performance_data: dict[str, Any] = None
    ) -> list[dict[str, Any]]:
        """
        Get recommended cases based on session performance
        
        Args:
            session_id: Completed session ID
            performance_data: Performance metrics from the session
            
        Returns:
            List of recommended cases with reasoning
        """
        try:
            logger.info(f"Generating case recommendations for session {session_id}")

            # Default performance data if not provided
            if not performance_data:
                performance_data = {
                    "overall_score": 87.5,
                    "diagnostic_accuracy": 85.0,
                    "communication_score": 88.0,
                    "time_efficiency": 82.0,
                    "areas_for_improvement": ["Time management", "Physical exam technique"],
                }

            recommendations = []

            # Analyze performance to determine baseline recommendations
            overall_score = performance_data.get("overall_score", 0)
            areas_for_improvement = performance_data.get("areas_for_improvement", [])

            if overall_score >= 85:
                # High performer - recommend advanced cases
                recommendations.extend(
                    [
                        self._build_base_recommendation(
                            "next-case-1",
                            "Your excellent performance indicates readiness for advanced challenges",
                        ),
                        self._build_base_recommendation(
                            "next-case-4",
                            "Complex case to further develop your clinical reasoning",
                        ),
                    ]
                )
            else:
                # Intermediate performer - recommend balanced cases
                recommendations.extend(
                    [
                        self._build_base_recommendation(
                            "next-case-2",
                            "Practice time management in emergency scenarios",
                        ),
                        self._build_base_recommendation(
                            "next-case-3",
                            "Develop skills in a different specialty",
                        ),
                    ]
                )

            if "time" in str(areas_for_improvement).lower():
                recommendations.append(
                    self._build_base_recommendation(
                        "next-case-2", "Focused practice on clinical time management"
                    )
                )

            if "physical" in str(areas_for_improvement).lower():
                recommendations.append(
                    self._build_base_recommendation(
                        "next-case-3", "Sharpen physical examination technique"
                    )
                )

            # Deduplicate while preserving order
            unique_recommendations: list[dict[str, Any]] = []
            seen_case_ids: set[str] = set()
            for item in recommendations:
                case_id = item.get("case_id") or item.get("case_id_override")
                if not case_id:
                    case_id = item.get("case_id", item.get("title"))
                if case_id not in seen_case_ids:
                    seen_case_ids.add(case_id)
                    unique_recommendations.append(item)

            # Limit to requested number of recommendations (default 2)
            unique_recommendations = unique_recommendations[: max(1, min(5, len(unique_recommendations)))]

            # Enrich with LLM-generated reasoning
            enriched_recommendations: list[dict[str, Any]] = []
            for rec in unique_recommendations:
                llm_reason = await self._generate_recommendation_reason(
                    rec, performance_data
                )
                rec["recommendation_reason"] = llm_reason
                enriched_recommendations.append(rec)

            logger.info(
                f"Generated {len(enriched_recommendations)} case recommendations for session {session_id}"
            )
            return enriched_recommendations

        except Exception as e:
            logger.error(f"Error generating case recommendations for session {session_id}: {str(e)}")
            # Return default recommendations on error
            return [
                self._build_base_recommendation(
                    "next-case-1", "Build on diagnostic reasoning skills"
                ),
                self._build_base_recommendation(
                    "next-case-2", "Practice time management"
                ),
            ]

    def _build_base_recommendation(self, case_key: str, fallback_reason: str) -> dict[str, Any]:
        """Create a recommendation payload using stored mock data."""
        case_record = self.cases.get(case_key, {}).copy()
        if not case_record:
            logger.warning("Requested case %s not found in mock catalogue", case_key)
        case_record.setdefault("case_id", case_key)
        case_record.setdefault("recommendation_reason", fallback_reason)
        return case_record

    async def _generate_recommendation_reason(
        self, case_data: dict[str, Any], performance_data: dict[str, Any]
    ) -> str:
        """Generate personalized recommendation copy via configured LLM."""
        llm = self._get_llm()

        system_prompt = (
            "You are a medical education coach recommending simulation cases to trainees. "
            "Provide a concise, professional recommendation (2 sentences max) linking the case "
            "to the trainee's recent performance trends."
        )

        learner_summary = (
            f"Overall score: {performance_data.get('overall_score', 'N/A')}%. "
            f"Diagnostic accuracy: {performance_data.get('diagnostic_accuracy', 'N/A')}%. "
            f"Communication: {performance_data.get('communication_score', 'N/A')}%. "
            f"Time efficiency: {performance_data.get('time_efficiency', 'N/A')}%. "
            f"Improvement areas: {', '.join(performance_data.get('areas_for_improvement', [])) or 'None listed'}."
        )

        objectives = case_data.get("learning_objectives", [])
        case_summary = (
            f"Case title: {case_data.get('title')}. Specialty: {case_data.get('specialty')}. "
            f"Difficulty: {case_data.get('difficulty')}. Objectives: {', '.join(objectives)}."
        )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(
                content=(
                    "Learner performance summary:\n"
                    f"{learner_summary}\n\n"
                    "Candidate case details:\n"
                    f"{case_summary}\n\n"
                    "Explain succinctly why this case is the appropriate next assignment."
                )
            ),
        ]

        try:
            result = await llm.ainvoke(messages)
            reason = (result.content or "").strip()
            if not reason:
                raise ValueError("LLM returned empty content")
            return reason
        except Exception as exc:
            logger.warning(
                "LLM recommendation generation failed; reverting to fallback reason.",
                exc_info=exc,
            )
            return case_data.get(
                "recommendation_reason",
                "Recommended to reinforce key clinical competencies highlighted by recent performance trends.",
            )

    def _get_llm(self):
        """Lazy initialise the configured large language model."""
        if self._llm is None:
            self._llm = create_llm()
        return self._llm

    async def get_case_by_id(self, case_id: str) -> dict[str, Any]:
        """
        Get case details by ID
        
        Args:
            case_id: Case identifier
            
        Returns:
            Case details dictionary
        """
        try:
            return self.cases.get(case_id, {})
        except Exception as e:
            logger.error(f"Error fetching case {case_id}: {str(e)}")
            return {}

    async def get_cases_by_specialty(self, specialty: str) -> list[dict[str, Any]]:
        """
        Get cases filtered by medical specialty
        
        Args:
            specialty: Medical specialty name
            
        Returns:
            List of cases in the specialty
        """
        try:
            specialty_cases = [
                case for case in self.cases.values()
                if case.get("specialty", "").lower() == specialty.lower()
            ]
            return specialty_cases
        except Exception as e:
            logger.error(f"Error fetching cases for specialty {specialty}: {str(e)}")
            return []

    async def get_cases_by_difficulty(self, difficulty: str) -> list[dict[str, Any]]:
        """
        Get cases filtered by difficulty level
        
        Args:
            difficulty: Difficulty level (beginner/intermediate/advanced)
            
        Returns:
            List of cases at the specified difficulty
        """
        try:
            difficulty_cases = [
                case for case in self.cases.values()
                if case.get("difficulty", "").lower() == difficulty.lower()
            ]
            return difficulty_cases
        except Exception as e:
            logger.error(f"Error fetching cases for difficulty {difficulty}: {str(e)}")
            return []


# Global case service instance
case_service = CaseService()
