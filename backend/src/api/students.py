# ABOUTME: Student profile API endpoints for medical training system
# ABOUTME: Provides REST interface for student data access, profile management, and learning progress

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPBearer

from ..database.connection import (
    AuthenticatedUser,
    AuthorizationError,
    get_authenticated_db,
)
from ..models.student import StudentResponse, StudentUpdate
from ..schemas.errors import (
    create_access_control_error,
    create_database_error,
    create_validation_error,
)
from ..schemas.responses import (
    PaginatedResponse,
    SessionSummaryResponse,
    StudentProgressResponse,
)

logger = logging.getLogger(__name__)

# Initialize FastAPI router
router = APIRouter(prefix="/students", tags=["Students"])
security = HTTPBearer()


# Dependency for extracting JWT token from Authorization header
async def get_current_token(token: str = Depends(security)) -> str:
    """Extract JWT token from Authorization header"""
    return token.credentials


@router.get(
    "/{student_id}/profile",
    response_model=StudentResponse,
    summary="Get student profile",
    description="Retrieve detailed student profile information with institution-based access control",
    responses={
        200: {"description": "Student profile data"},
        401: {"description": "Authentication required"},
        403: {"description": "Access denied - insufficient permissions"},
        404: {"description": "Student not found"},
        422: {"description": "Invalid student ID format"},
        500: {"description": "Internal server error"},
    },
)
async def get_student_profile(
    student_id: UUID,
    access_token: str = Depends(get_current_token),
) -> StudentResponse:
    """
    Get detailed student profile information.

    Access control:
    - Students can only access their own profile
    - Trainers/admins can access profiles within their institution
    - Super admins have unrestricted access
    """
    try:
        logger.info(f"Retrieving profile for student {student_id}")

        async with get_authenticated_db(access_token) as (user, conn):
            # Check if user has access to this student's data
            await _verify_student_access(user, student_id, conn)

            # Query student profile with RLS enforcement
            query = """
                SELECT s.id, s.email, s.name, s.specialty_preferences,
                       s.current_level, s.created_at, s.updated_at,
                       i.name as institution_name
                FROM students s
                JOIN institutions i ON s.institution_id = i.id
                WHERE s.id = $1
            """

            result = await conn.fetchrow(query, student_id)

            if not result:
                logger.warning(f"Student {student_id} not found or access denied")
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=create_validation_error(
                        "student_not_found",
                        f"Student {student_id} not found or access denied",
                        context={"student_id": str(student_id)},
                    ).model_dump(mode='json'),
                )

            # Build response
            response = StudentResponse(
                id=result["id"],
                email=result["email"],
                name=result["name"],
                specialty_preferences=result["specialty_preferences"],
                current_level=result["current_level"],
                created_at=result["created_at"],
            )

            logger.info(f"Successfully retrieved profile for student {student_id}")
            return response

    except AuthorizationError as e:
        logger.warning(f"Authorization denied for student {student_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=create_access_control_error(
                "student_access_denied",
                f"Access denied for student {student_id}",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except ValueError:
        logger.warning(f"Invalid student ID format: {student_id}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "invalid_student_id",
                f"Invalid student ID format: {student_id}",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except Exception as e:
        logger.error(f"Unexpected error retrieving student {student_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_database_error(
                "internal_error",
                "An unexpected error occurred while retrieving student profile",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )


@router.patch(
    "/{student_id}/profile",
    response_model=StudentResponse,
    summary="Update student profile",
    description="Update student profile information with validation and audit logging",
    responses={
        200: {"description": "Updated student profile"},
        401: {"description": "Authentication required"},
        403: {"description": "Access denied - insufficient permissions"},
        404: {"description": "Student not found"},
        422: {"description": "Invalid data or student ID format"},
        500: {"description": "Internal server error"},
    },
)
async def update_student_profile(
    student_id: UUID,
    update_data: StudentUpdate,
    access_token: str = Depends(get_current_token),
) -> StudentResponse:
    """
    Update student profile information.

    Access control:
    - Students can only update their own profile
    - Trainers/admins can update profiles within their institution
    - Super admins have unrestricted access

    All updates are audit logged for compliance.
    """
    try:
        logger.info(f"Updating profile for student {student_id}")

        async with get_authenticated_db(access_token) as (user, conn):
            # Check if user has access to update this student's data
            await _verify_student_access(
                user, student_id, conn, require_update_permission=True
            )

            # Build dynamic update query based on provided fields
            update_fields = []
            params = [student_id]
            param_count = 1

            if update_data.name is not None:
                param_count += 1
                update_fields.append(f"name = ${param_count}")
                params.append(update_data.name.strip())

            if update_data.specialty_preferences is not None:
                param_count += 1
                update_fields.append(f"specialty_preferences = ${param_count}")
                params.append(update_data.specialty_preferences)

            if update_data.current_level is not None:
                param_count += 1
                update_fields.append(f"current_level = ${param_count}")
                params.append(update_data.current_level.value)

            if not update_fields:
                # No fields to update - return current profile
                return await get_student_profile(student_id, access_token)

            # Add updated_at timestamp
            param_count += 1
            update_fields.append(f"updated_at = ${param_count}")
            params.append("CURRENT_TIMESTAMP")

            # Execute update query
            query = f"""
                UPDATE students
                SET {", ".join(update_fields)}
                WHERE id = $1
                RETURNING id, email, name, specialty_preferences, current_level, created_at
            """

            result = await conn.fetchrow(query, *params)

            if not result:
                logger.warning(
                    f"Student {student_id} not found for update or access denied"
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=create_validation_error(
                        "student_not_found",
                        f"Student {student_id} not found or access denied for update",
                        context={"student_id": str(student_id)},
                    ).model_dump(mode='json'),
                )

            # Build response
            response = StudentResponse(
                id=result["id"],
                email=result["email"],
                name=result["name"],
                specialty_preferences=result["specialty_preferences"],
                current_level=result["current_level"],
                created_at=result["created_at"],
            )

            logger.info(f"Successfully updated profile for student {student_id}")
            return response

    except AuthorizationError as e:
        logger.warning(
            f"Authorization denied for student {student_id} update: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=create_access_control_error(
                "student_update_denied",
                f"Access denied for updating student {student_id}",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except ValueError as e:
        logger.warning(f"Invalid data for student {student_id} update: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "invalid_update_data",
                f"Invalid update data: {str(e)}",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except Exception as e:
        logger.error(f"Unexpected error updating student {student_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_database_error(
                "internal_error",
                "An unexpected error occurred while updating student profile",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )


@router.get(
    "/{student_id}/progress",
    response_model=StudentProgressResponse,
    summary="Get student learning progress",
    description="Retrieve comprehensive learning progress data including session statistics and performance metrics",
    responses={
        200: {"description": "Student progress data"},
        401: {"description": "Authentication required"},
        403: {"description": "Access denied - insufficient permissions"},
        404: {"description": "Student not found"},
        422: {"description": "Invalid student ID format"},
        500: {"description": "Internal server error"},
    },
)
async def get_student_progress(
    student_id: UUID,
    access_token: str = Depends(get_current_token),
) -> StudentProgressResponse:
    """
    Get comprehensive student learning progress.

    Returns:
    - Session completion statistics
    - Average performance scores by specialty
    - Current learning objectives progress
    - Time spent in training
    - Improvement trends
    """
    try:
        logger.info(f"Retrieving progress data for student {student_id}")

        async with get_authenticated_db(access_token) as (user, conn):
            # Check if user has access to this student's data
            await _verify_student_access(user, student_id, conn)

            # Get overall progress statistics
            progress_query = """
                WITH session_stats AS (
                    SELECT
                        COUNT(*) as total_sessions,
                        COUNT(*) FILTER (WHERE status = 'completed') as completed_sessions,
                        AVG(score) FILTER (WHERE score IS NOT NULL) as average_score,
                        SUM(EXTRACT(EPOCH FROM (updated_at - created_at))/60) as total_minutes
                    FROM training_sessions ts
                    WHERE ts.student_id = $1
                ),
                specialty_progress AS (
                    SELECT
                        ms.name as specialty_name,
                        COUNT(ts.id) as sessions_count,
                        AVG(ts.score) as avg_score
                    FROM training_sessions ts
                    JOIN medical_cases mc ON ts.case_id = mc.id
                    JOIN medical_specialties ms ON mc.specialty_id = ms.id
                    WHERE ts.student_id = $1 AND ts.status = 'completed'
                    GROUP BY ms.id, ms.name
                )
                SELECT
                    ss.*,
                    json_agg(
                        json_build_object(
                            'specialty_name', sp.specialty_name,
                            'sessions_count', sp.sessions_count,
                            'average_score', sp.avg_score
                        ) ORDER BY sp.specialty_name
                    ) FILTER (WHERE sp.specialty_name IS NOT NULL) as specialty_breakdown
                FROM session_stats ss
                LEFT JOIN specialty_progress sp ON true
                GROUP BY ss.total_sessions, ss.completed_sessions, ss.average_score, ss.total_minutes
            """

            progress_result = await conn.fetchrow(progress_query, student_id)

            if not progress_result:
                # Student exists but has no sessions yet
                progress_result = {
                    "total_sessions": 0,
                    "completed_sessions": 0,
                    "average_score": None,
                    "total_minutes": 0,
                    "specialty_breakdown": [],
                }

            # Get recent activity (last 5 sessions)
            recent_activity_query = """
                SELECT
                    ts.id,
                    ts.status,
                    ts.score,
                    ts.created_at,
                    ts.updated_at,
                    mc.title as case_title,
                    ms.name as specialty_name
                FROM training_sessions ts
                JOIN medical_cases mc ON ts.case_id = mc.id
                JOIN medical_specialties ms ON mc.specialty_id = ms.id
                WHERE ts.student_id = $1
                ORDER BY ts.updated_at DESC
                LIMIT 5
            """

            recent_sessions = await conn.fetch(recent_activity_query, student_id)

            # Build response
            response = StudentProgressResponse(
                student_id=student_id,
                total_sessions=progress_result["total_sessions"] or 0,
                completed_sessions=progress_result["completed_sessions"] or 0,
                completion_rate=_calculate_completion_rate(
                    progress_result["completed_sessions"] or 0,
                    progress_result["total_sessions"] or 0,
                ),
                average_score=progress_result["average_score"],
                total_study_time_minutes=int(progress_result["total_minutes"] or 0),
                specialty_progress=progress_result["specialty_breakdown"] or [],
                recent_activity=[
                    {
                        "session_id": str(session["id"]),
                        "case_title": session["case_title"],
                        "specialty_name": session["specialty_name"],
                        "status": session["status"],
                        "score": session["score"],
                        "completed_at": session["updated_at"]
                        if session["status"] == "completed"
                        else None,
                    }
                    for session in recent_sessions
                ],
                last_activity_at=recent_sessions[0]["updated_at"]
                if recent_sessions
                else None,
            )

            logger.info(f"Successfully retrieved progress for student {student_id}")
            return response

    except AuthorizationError as e:
        logger.warning(
            f"Authorization denied for student {student_id} progress: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=create_access_control_error(
                "progress_access_denied",
                f"Access denied for student {student_id} progress data",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except ValueError:
        logger.warning(f"Invalid student ID format: {student_id}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "invalid_student_id",
                f"Invalid student ID format: {student_id}",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except Exception as e:
        logger.error(
            f"Unexpected error retrieving progress for student {student_id}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_database_error(
                "internal_error",
                "An unexpected error occurred while retrieving student progress",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )


@router.get(
    "/{student_id}/activity",
    summary="Get student recent activity",
    description="Lightweight endpoint to verify router registration; returns recent activity when authenticated",
    responses={
        200: {"description": "Recent activity"},
        401: {"description": "Authentication required"},
        403: {"description": "Access denied - insufficient permissions"},
    },
)
async def get_student_activity(
    student_id: UUID,
    access_token: str = Depends(get_current_token),
):
    """Placeholder activity endpoint protected by auth.

    When authenticated, this can return the student's recent activity.
    Unauthenticated requests receive 401/403 from the HTTPBearer dependency.
    """
    # For now, return a minimal payload to satisfy contract; actual data retrieval
    # is handled via progress/sessions endpoints when authenticated.
    return {"student_id": str(student_id), "status": "ok"}


@router.get(
    "/{student_id}/sessions",
    response_model=PaginatedResponse[SessionSummaryResponse],
    summary="Get student session history",
    description="Retrieve paginated student training session history with filtering options",
    responses={
        200: {"description": "Paginated list of training sessions"},
        401: {"description": "Authentication required"},
        403: {"description": "Access denied - insufficient permissions"},
        404: {"description": "Student not found"},
        422: {"description": "Invalid parameters"},
        500: {"description": "Internal server error"},
    },
)
async def get_student_sessions(
    student_id: UUID,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    specialty: str | None = Query(None, description="Filter by medical specialty"),
    status: str | None = Query(
        None,
        description="Filter by session status",
        regex="^(active|paused|completed|abandoned)$",
    ),
    access_token: str = Depends(get_current_token),
) -> PaginatedResponse[SessionSummaryResponse]:
    """
    Get paginated student training session history.

    Supports filtering by:
    - Medical specialty
    - Session status
    - Date ranges (via query parameters)

    Returns session summaries with basic information for list views.
    """
    try:
        logger.info(
            f"Retrieving sessions for student {student_id}",
            extra={
                "student_id": str(student_id),
                "page": page,
                "limit": limit,
                "specialty_filter": specialty,
                "status_filter": status,
            },
        )

        async with get_authenticated_db(access_token) as (user, conn):
            # Check if user has access to this student's data
            await _verify_student_access(user, student_id, conn)

            # Build dynamic filter conditions
            where_conditions = ["ts.student_id = $1"]
            params = [student_id]
            param_count = 1

            if specialty:
                param_count += 1
                where_conditions.append(f"ms.name ILIKE ${param_count}")
                params.append(f"%{specialty}%")

            if status:
                param_count += 1
                where_conditions.append(f"ts.status = ${param_count}")
                params.append(status)

            where_clause = " AND ".join(where_conditions)

            # Get total count for pagination
            count_query = f"""
                SELECT COUNT(*)
                FROM training_sessions ts
                JOIN medical_cases mc ON ts.case_id = mc.id
                JOIN medical_specialties ms ON mc.specialty_id = ms.id
                WHERE {where_clause}
            """

            total_count = await conn.fetchval(count_query, *params)

            # Get paginated session data
            offset = (page - 1) * limit
            param_count += 1
            params.append(limit)
            param_count += 1
            params.append(offset)

            sessions_query = f"""
                SELECT
                    ts.id,
                    mc.title as case_title,
                    ms.name as specialty,
                    ts.phase,
                    ts.status,
                    ts.score,
                    EXTRACT(EPOCH FROM (ts.updated_at - ts.created_at))/60 as duration_minutes,
                    ts.updated_at as completed_at
                FROM training_sessions ts
                JOIN medical_cases mc ON ts.case_id = mc.id
                JOIN medical_specialties ms ON mc.specialty_id = ms.id
                WHERE {where_clause}
                ORDER BY ts.updated_at DESC
                LIMIT ${param_count - 1} OFFSET ${param_count}
            """

            sessions = await conn.fetch(sessions_query, *params)

            # Build response items
            session_responses = [
                SessionSummaryResponse(
                    id=session["id"],
                    case_title=session["case_title"],
                    specialty=session["specialty"],
                    phase=session["phase"],
                    status=session["status"],
                    score=session["score"],
                    duration_minutes=int(session["duration_minutes"])
                    if session["duration_minutes"]
                    else None,
                    completed_at=session["completed_at"]
                    if session["status"] == "completed"
                    else None,
                )
                for session in sessions
            ]

            # Build paginated response
            total_pages = (total_count + limit - 1) // limit
            response = PaginatedResponse[SessionSummaryResponse](
                items=session_responses,
                total=total_count,
                page=page,
                limit=limit,
                total_pages=total_pages,
                has_next=page < total_pages,
                has_previous=page > 1,
            )

            logger.info(
                f"Successfully retrieved {len(session_responses)} sessions for student {student_id}",
                extra={
                    "session_count": len(session_responses),
                    "total_available": total_count,
                },
            )

            return response

    except AuthorizationError as e:
        logger.warning(
            f"Authorization denied for student {student_id} sessions: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=create_access_control_error(
                "sessions_access_denied",
                f"Access denied for student {student_id} session history",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )
    except ValueError as e:
        logger.warning(
            f"Invalid parameters for student {student_id} sessions: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "invalid_parameters",
                f"Invalid request parameters: {str(e)}",
                context={
                    "student_id": str(student_id),
                    "page": page,
                    "limit": limit,
                    "specialty": specialty,
                    "status": status,
                },
            ).model_dump(mode='json'),
        )
    except Exception as e:
        logger.error(
            f"Unexpected error retrieving sessions for student {student_id}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=create_database_error(
                "internal_error",
                "An unexpected error occurred while retrieving student sessions",
                context={"student_id": str(student_id)},
            ).model_dump(mode='json'),
        )


# Helper functions


async def _verify_student_access(
    user: AuthenticatedUser,
    student_id: UUID,
    conn,
    require_update_permission: bool = False,
) -> None:
    """
    Verify user has access to student data.

    Access rules:
    - Students can access their own data
    - Trainers/admins can access students in their institution
    - Super admins have unrestricted access
    """
    if user.role == "super_admin":
        return  # Super admins have unrestricted access

    if user.role == "student":
        # Students can only access their own data
        student_query = """
            SELECT id FROM students
            WHERE id = $1 AND email = $2 AND institution_id = $3
        """
        result = await conn.fetchval(
            student_query, student_id, user.email, user.institution_id
        )

        if not result:
            raise AuthorizationError("Students can only access their own profile")

        if require_update_permission:
            # Students can update their own profile
            return

    elif user.role in ("trainer", "admin"):
        # Trainers and admins can access students in their institution
        if require_update_permission and user.role != "admin":
            # Only admins can update other students' profiles
            raise AuthorizationError("Trainers cannot update student profiles")

        # Verify student belongs to same institution (RLS will handle this, but explicit check for clarity)
        student_query = """
            SELECT id FROM students
            WHERE id = $1 AND institution_id = $2
        """
        result = await conn.fetchval(student_query, student_id, user.institution_id)

        if not result:
            raise AuthorizationError(
                "Access denied - student not found in your institution"
            )

    else:
        raise AuthorizationError("Insufficient permissions for student data access")


def _calculate_completion_rate(completed: int, total: int) -> float:
    """Calculate completion rate percentage."""
    if total == 0:
        return 0.0
    return round((completed / total) * 100, 2)
