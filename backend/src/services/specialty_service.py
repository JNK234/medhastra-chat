# ABOUTME: Medical specialty management service with Supabase RLS compliance
# ABOUTME: Provides specialty listing, case management, and student progress tracking

import logging
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from ..config import is_pilot_mode
from ..database.connection import (
    AuthorizationError,
    get_authenticated_db,
    verify_user_access,
)
from ..models.medical_case import DifficultyLevel, MedicalCaseSummary
from ..models.medical_specialty import (
    MedicalSpecialtyResponse,
    SpecialtyStats,
    SpecialtySummary,
)

logger = logging.getLogger(__name__)


class CasePrerequisites(BaseModel):
    """Case prerequisites and requirements model"""

    case_id: UUID = Field(..., description="Case identifier")
    title: str = Field(..., description="Case title")
    difficulty_level: DifficultyLevel = Field(..., description="Case difficulty")
    required_level: DifficultyLevel = Field(
        ..., description="Minimum student level required"
    )
    prerequisite_cases: list[UUID] = Field(
        default_factory=list, description="Cases that must be completed first"
    )
    estimated_duration_minutes: int = Field(
        ..., ge=15, le=120, description="Estimated completion time"
    )
    learning_objectives: list[str] = Field(
        ..., description="Educational goals for this case"
    )
    completion_requirements: dict[str, Any] = Field(
        default_factory=dict, description="Requirements to complete case"
    )

    class Config:
        json_encoders = {UUID: str}


class StudentProgress(BaseModel):
    """Student progress and recommendations model"""

    student_id: UUID = Field(..., description="Student identifier")
    completed_cases: list[UUID] = Field(
        default_factory=list, description="Successfully completed cases"
    )
    current_level: DifficultyLevel = Field(
        ..., description="Current student proficiency level"
    )
    recommended_cases: list[UUID] = Field(
        default_factory=list, description="Recommended next cases"
    )
    blocked_cases: list[UUID] = Field(
        default_factory=list, description="Cases requiring prerequisites"
    )
    average_score: float = Field(
        default=0.0, ge=0.0, le=100.0, description="Average case score"
    )

    class Config:
        json_encoders = {UUID: str}


class SpecialtyServiceError(Exception):
    """Custom exception for specialty service operations"""

    def __init__(self, message: str, error_code: str = "SPECIALTY_SERVICE_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(message)


class SpecialtyService:
    """
    Medical specialty management service with Supabase RLS compliance.

    Provides specialty listing, case management, and student progress tracking
    while respecting institution boundaries and user permissions.
    """

    def __init__(self):
        """Initialize the specialty service"""
        self.name = "SpecialtyService"
        logger.info(f"Initialized {self.name}")

    async def list_specialties(self, access_token: str) -> list[SpecialtySummary]:
        """
        List all active medical specialties available to the authenticated user.

        Args:
            access_token: JWT access token for authentication

        Returns:
            List of specialty summaries with case counts

        Raises:
            SpecialtyServiceError: If listing fails
            AuthorizationError: If user lacks permissions
        """
        # In pilot mode, return mock data
        if is_pilot_mode():
            from .mock_data import get_mock_specialties
            mock_specialties = get_mock_specialties()
            return [
                SpecialtySummary(
                    id=spec["id"],
                    name=spec["name"],
                    description=spec["description"],
                    case_count=spec["cases_count"],
                    difficulty_distribution={
                        "beginner": 2,
                        "intermediate": 2,
                        "advanced": 1
                    },
                    is_active=spec["is_active"],
                    created_at=spec["created_at"]
                )
                for spec in mock_specialties
            ]

        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user has basic read access
                await verify_user_access(user, required_permission="read:specialties")

                # Query active specialties with RLS applied
                query = """
                    SELECT
                        s.id,
                        s.name,
                        s.description,
                        s.case_count,
                        s.difficulty_distribution,
                        s.is_active,
                        s.created_at
                    FROM medical_specialties s
                    WHERE s.is_active = true
                    ORDER BY s.name ASC
                """

                rows = await conn.fetch(query)

                if not rows:
                    logger.info(f"No active specialties found for user {user.user_id}")
                    return []

                specialties = []
                for row in rows:
                    # Handle difficulty_distribution JSON parsing
                    difficulty_dist = row["difficulty_distribution"] or {}
                    if isinstance(difficulty_dist, str):
                        import json
                        try:
                            difficulty_dist = json.loads(difficulty_dist)
                        except (json.JSONDecodeError, TypeError):
                            difficulty_dist = {}

                    specialty = SpecialtySummary(
                        id=row["id"],
                        name=row["name"],
                        case_count=row["case_count"] or 0,
                        difficulty_distribution=difficulty_dist,
                    )
                    specialties.append(specialty)

                logger.info(
                    f"Retrieved {len(specialties)} specialties for user {user.user_id}"
                )
                return specialties

        except AuthorizationError:
            raise
        except Exception as e:
            logger.error(f"Error listing specialties: {str(e)}")
            raise SpecialtyServiceError(
                f"Failed to list specialties: {str(e)}", "SPECIALTY_LIST_ERROR"
            ) from e

    async def get_specialty(
        self, specialty_id: UUID, access_token: str
    ) -> MedicalSpecialtyResponse:
        """
        Get detailed information about a specific medical specialty.

        Args:
            specialty_id: UUID of the specialty
            access_token: JWT access token for authentication

        Returns:
            Detailed specialty information with metadata

        Raises:
            SpecialtyServiceError: If specialty not found or access fails
            AuthorizationError: If user lacks permissions
        """
        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user has read access
                await verify_user_access(user, required_permission="read:specialties")

                # Query specialty with RLS applied
                query = """
                    SELECT
                        s.id,
                        s.name,
                        s.description,
                        s.case_count,
                        s.difficulty_distribution,
                        s.is_active,
                        s.created_at,
                        s.updated_at
                    FROM medical_specialties s
                    WHERE s.id = $1 AND s.is_active = true
                """

                row = await conn.fetchrow(query, specialty_id)

                if not row:
                    raise SpecialtyServiceError(
                        f"Specialty {specialty_id} not found or not accessible",
                        "SPECIALTY_NOT_FOUND",
                    )

                specialty = MedicalSpecialtyResponse(
                    id=row["id"],
                    name=row["name"],
                    description=row["description"],
                    case_count=row["case_count"] or 0,
                    difficulty_distribution=row["difficulty_distribution"] or {},
                    is_active=row["is_active"],
                    created_at=row["created_at"],
                )

                logger.info(
                    f"Retrieved specialty {specialty_id} for user {user.user_id}"
                )
                return specialty

        except AuthorizationError:
            raise
        except SpecialtyServiceError:
            raise
        except Exception as e:
            logger.error(f"Error getting specialty {specialty_id}: {str(e)}")
            raise SpecialtyServiceError(
                f"Failed to get specialty: {str(e)}", "SPECIALTY_GET_ERROR"
            ) from e

    async def get_specialty_cases(
        self,
        specialty_id: UUID,
        access_token: str,
        difficulty_filter: DifficultyLevel | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[MedicalCaseSummary]:
        """
        Get list of medical cases for a specific specialty.

        Args:
            specialty_id: UUID of the specialty
            access_token: JWT access token for authentication
            difficulty_filter: Optional filter by difficulty level
            limit: Maximum number of cases to return
            offset: Number of cases to skip (for pagination)

        Returns:
            List of case summaries for the specialty

        Raises:
            SpecialtyServiceError: If cases cannot be retrieved
            AuthorizationError: If user lacks permissions
        """
        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user has case access
                await verify_user_access(user, required_permission="read:cases")

                # Build query with optional difficulty filter
                base_query = """
                    SELECT
                        c.id,
                        c.title,
                        c.difficulty_level,
                        c.presenting_symptoms,
                        c.learning_objectives,
                        c.is_active
                    FROM medical_cases c
                    WHERE c.specialty_id = $1
                    AND c.is_active = true
                """

                params = [specialty_id]
                param_count = 1

                if difficulty_filter:
                    param_count += 1
                    base_query += f" AND c.difficulty_level = ${param_count}"
                    params.append(difficulty_filter.value)

                # Add ordering and pagination
                base_query += f"""
                    ORDER BY c.created_at DESC
                    LIMIT ${param_count + 1} OFFSET ${param_count + 2}
                """
                params.extend([limit, offset])

                rows = await conn.fetch(base_query, *params)

                if not rows:
                    logger.info(
                        f"No cases found for specialty {specialty_id} "
                        f"with difficulty {difficulty_filter}"
                    )
                    return []

                cases = []
                for row in rows:
                    case = MedicalCaseSummary(
                        id=row["id"],
                        title=row["title"],
                        difficulty_level=DifficultyLevel(row["difficulty_level"]),
                        presenting_symptoms=row["presenting_symptoms"] or [],
                    )
                    cases.append(case)

                logger.info(
                    f"Retrieved {len(cases)} cases for specialty {specialty_id} "
                    f"for user {user.user_id}"
                )
                return cases

        except AuthorizationError:
            raise
        except Exception as e:
            logger.error(f"Error getting cases for specialty {specialty_id}: {str(e)}")
            raise SpecialtyServiceError(
                f"Failed to get specialty cases: {str(e)}", "SPECIALTY_CASES_ERROR"
            ) from e

    async def get_case_prerequisites(
        self, case_id: UUID, access_token: str
    ) -> CasePrerequisites:
        """
        Get prerequisites and requirements for a specific medical case.

        Args:
            case_id: UUID of the case
            access_token: JWT access token for authentication

        Returns:
            Case prerequisites and requirements

        Raises:
            SpecialtyServiceError: If case not found or access fails
            AuthorizationError: If user lacks permissions
        """
        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user has case access
                await verify_user_access(user, required_permission="read:cases")

                # Query case with prerequisites
                case_query = """
                    SELECT
                        c.id,
                        c.title,
                        c.difficulty_level,
                        c.learning_objectives,
                        c.is_active
                    FROM medical_cases c
                    WHERE c.id = $1 AND c.is_active = true
                """

                case_row = await conn.fetchrow(case_query, case_id)

                if not case_row:
                    raise SpecialtyServiceError(
                        f"Case {case_id} not found or not accessible",
                        "CASE_NOT_FOUND",
                    )

                # For now, we'll determine prerequisites based on difficulty level
                # In a full implementation, this would come from a prerequisites table
                required_level = case_row["difficulty_level"]
                prerequisite_cases = []

                # Simple logic: beginner cases have no prerequisites
                # Intermediate cases require completion of beginner cases in same specialty
                # Advanced cases require completion of intermediate cases
                if case_row["difficulty_level"] in ["intermediate", "advanced"]:
                    prereq_difficulty = (
                        "beginner"
                        if case_row["difficulty_level"] == "intermediate"
                        else "intermediate"
                    )

                    prereq_query = """
                        SELECT c2.id
                        FROM medical_cases c1
                        JOIN medical_cases c2 ON c1.specialty_id = c2.specialty_id
                        WHERE c1.id = $1
                        AND c2.difficulty_level = $2
                        AND c2.is_active = true
                        ORDER BY c2.created_at ASC
                        LIMIT 3
                    """

                    prereq_rows = await conn.fetch(
                        prereq_query, case_id, prereq_difficulty
                    )
                    prerequisite_cases = [row["id"] for row in prereq_rows]

                # Estimate duration based on difficulty
                duration_map = {
                    "beginner": 30,
                    "intermediate": 45,
                    "advanced": 60,
                }

                estimated_duration = duration_map.get(case_row["difficulty_level"], 45)

                # Basic completion requirements
                completion_requirements = {
                    "min_score": 70.0,
                    "phases_required": [
                        "history_collection",
                        "physical_examination",
                        "differential_diagnosis",
                        "assessment",
                        "treatment_planning",
                    ],
                    "safety_check": case_row["difficulty_level"] == "advanced",
                }

                prerequisites = CasePrerequisites(
                    case_id=case_row["id"],
                    title=case_row["title"],
                    difficulty_level=DifficultyLevel(case_row["difficulty_level"]),
                    required_level=DifficultyLevel(required_level),
                    prerequisite_cases=prerequisite_cases,
                    estimated_duration_minutes=estimated_duration,
                    learning_objectives=case_row["learning_objectives"] or [],
                    completion_requirements=completion_requirements,
                )

                logger.info(
                    f"Retrieved prerequisites for case {case_id} for user {user.user_id}"
                )
                return prerequisites

        except AuthorizationError:
            raise
        except SpecialtyServiceError:
            raise
        except Exception as e:
            logger.error(f"Error getting prerequisites for case {case_id}: {str(e)}")
            raise SpecialtyServiceError(
                f"Failed to get case prerequisites: {str(e)}",
                "CASE_PREREQUISITES_ERROR",
            ) from e

    async def get_student_progress_recommendations(
        self, student_id: UUID, specialty_id: UUID, access_token: str
    ) -> StudentProgress:
        """
        Get student progress and case recommendations for a specialty.

        Args:
            student_id: UUID of the student
            specialty_id: UUID of the specialty
            access_token: JWT access token for authentication

        Returns:
            Student progress with recommendations

        Raises:
            SpecialtyServiceError: If progress cannot be calculated
            AuthorizationError: If user lacks permissions
        """
        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user can access this student's data
                if user.user_id != str(student_id) and user.role not in [
                    "trainer",
                    "admin",
                    "super_admin",
                ]:
                    raise AuthorizationError("Cannot access another student's progress")

                await verify_user_access(user, required_permission="read:progress")

                # Get completed cases and scores
                completed_query = """
                    SELECT
                        ts.case_id,
                        ts.final_score,
                        c.difficulty_level
                    FROM training_sessions ts
                    JOIN medical_cases c ON ts.case_id = c.id
                    WHERE ts.student_id = $1
                    AND c.specialty_id = $2
                    AND ts.is_completed = true
                    AND ts.final_score >= 70.0
                    ORDER BY ts.completed_at DESC
                """

                completed_rows = await conn.fetch(
                    completed_query, student_id, specialty_id
                )
                completed_cases = [row["case_id"] for row in completed_rows]

                # Calculate average score
                if completed_rows:
                    avg_score = sum(row["final_score"] for row in completed_rows) / len(
                        completed_rows
                    )
                else:
                    avg_score = 0.0

                # Determine current level based on completed cases
                beginner_completed = any(
                    row["difficulty_level"] == "beginner" for row in completed_rows
                )
                intermediate_completed = any(
                    row["difficulty_level"] == "intermediate" for row in completed_rows
                )

                if intermediate_completed:
                    current_level = DifficultyLevel.ADVANCED
                elif beginner_completed:
                    current_level = DifficultyLevel.INTERMEDIATE
                else:
                    current_level = DifficultyLevel.BEGINNER

                # Get recommended cases (cases at appropriate level not yet completed)
                rec_query = """
                    SELECT c.id
                    FROM medical_cases c
                    WHERE c.specialty_id = $1
                    AND c.difficulty_level = $2
                    AND c.is_active = true
                    AND c.id NOT IN (
                        SELECT UNNEST($3::uuid[])
                    )
                    ORDER BY c.created_at ASC
                    LIMIT 5
                """

                rec_rows = await conn.fetch(
                    rec_query, specialty_id, current_level.value, completed_cases
                )
                recommended_cases = [row["id"] for row in rec_rows]

                # Get blocked cases (cases requiring prerequisites not yet met)
                blocked_query = """
                    SELECT c.id
                    FROM medical_cases c
                    WHERE c.specialty_id = $1
                    AND c.difficulty_level IN ('intermediate', 'advanced')
                    AND c.is_active = true
                    AND c.id NOT IN (
                        SELECT UNNEST($2::uuid[])
                    )
                    AND (
                        (c.difficulty_level = 'intermediate' AND $3 = 'beginner') OR
                        (c.difficulty_level = 'advanced' AND $3 IN ('beginner', 'intermediate'))
                    )
                    LIMIT 10
                """

                blocked_rows = await conn.fetch(
                    blocked_query, specialty_id, completed_cases, current_level.value
                )
                blocked_cases = [row["id"] for row in blocked_rows]

                progress = StudentProgress(
                    student_id=student_id,
                    completed_cases=completed_cases,
                    current_level=current_level,
                    recommended_cases=recommended_cases,
                    blocked_cases=blocked_cases,
                    average_score=round(avg_score, 1),
                )

                logger.info(
                    f"Retrieved progress for student {student_id} "
                    f"in specialty {specialty_id}"
                )
                return progress

        except AuthorizationError:
            raise
        except Exception as e:
            logger.error(
                f"Error getting progress for student {student_id} "
                f"in specialty {specialty_id}: {str(e)}"
            )
            raise SpecialtyServiceError(
                f"Failed to get student progress: {str(e)}",
                "STUDENT_PROGRESS_ERROR",
            ) from e

    async def get_specialty_statistics(
        self, specialty_id: UUID, access_token: str
    ) -> SpecialtyStats:
        """
        Get statistical information about a medical specialty.

        Args:
            specialty_id: UUID of the specialty
            access_token: JWT access token for authentication

        Returns:
            Specialty statistics and analytics

        Raises:
            SpecialtyServiceError: If statistics cannot be calculated
            AuthorizationError: If user lacks permissions
        """
        try:
            async with get_authenticated_db(access_token) as (user, conn):
                # Verify user has analytics access
                await verify_user_access(
                    user, required_role="trainer", required_permission="read:analytics"
                )

                # Get specialty and case statistics
                stats_query = """
                    SELECT
                        s.id as specialty_id,
                        COUNT(c.id) as total_cases,
                        COUNT(CASE WHEN c.is_active THEN 1 END) as active_cases,
                        AVG(CASE WHEN ts.final_score IS NOT NULL THEN ts.final_score END) as avg_completion_rate
                    FROM medical_specialties s
                    LEFT JOIN medical_cases c ON s.id = c.specialty_id
                    LEFT JOIN training_sessions ts ON c.id = ts.case_id AND ts.is_completed = true
                    WHERE s.id = $1
                    GROUP BY s.id
                """

                stats_row = await conn.fetchrow(stats_query, specialty_id)

                if not stats_row:
                    raise SpecialtyServiceError(
                        f"Specialty {specialty_id} not found", "SPECIALTY_NOT_FOUND"
                    )

                # Get difficulty distribution
                diff_query = """
                    SELECT
                        c.difficulty_level,
                        COUNT(*) as count,
                        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER() as percentage
                    FROM medical_cases c
                    WHERE c.specialty_id = $1 AND c.is_active = true
                    GROUP BY c.difficulty_level
                """

                diff_rows = await conn.fetch(diff_query, specialty_id)
                case_distribution = {
                    row["difficulty_level"]: round(row["percentage"], 1)
                    for row in diff_rows
                }

                # Get popular cases
                popular_query = """
                    SELECT
                        c.id,
                        c.title,
                        COUNT(ts.id) as session_count
                    FROM medical_cases c
                    LEFT JOIN training_sessions ts ON c.id = ts.case_id
                    WHERE c.specialty_id = $1 AND c.is_active = true
                    GROUP BY c.id, c.title
                    ORDER BY session_count DESC
                    LIMIT 5
                """

                popular_rows = await conn.fetch(popular_query, specialty_id)
                popular_cases = [
                    {
                        "id": str(row["id"]),
                        "title": row["title"],
                        "sessions": row["session_count"],
                    }
                    for row in popular_rows
                ]

                stats = SpecialtyStats(
                    specialty_id=specialty_id,
                    total_cases=stats_row["total_cases"] or 0,
                    active_cases=stats_row["active_cases"] or 0,
                    case_distribution=case_distribution,
                    average_completion_rate=round(
                        stats_row["avg_completion_rate"] or 0.0, 1
                    ),
                    popular_cases=popular_cases,
                )

                logger.info(
                    f"Retrieved statistics for specialty {specialty_id} "
                    f"for user {user.user_id}"
                )
                return stats

        except AuthorizationError:
            raise
        except SpecialtyServiceError:
            raise
        except Exception as e:
            logger.error(
                f"Error getting statistics for specialty {specialty_id}: {str(e)}"
            )
            raise SpecialtyServiceError(
                f"Failed to get specialty statistics: {str(e)}",
                "SPECIALTY_STATS_ERROR",
            ) from e
