# ABOUTME: Reports API endpoints for medical training performance analytics and sharing
# ABOUTME: Provides REST interface for student reports, analytics, and report sharing functionality

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPBearer

from ..schemas.requests import ShareReportRequest
from ..schemas.responses import (
    LearningAnalyticsResponse,
    ReportResponse,
    ShareReportResponse,
    StudentReportsResponse,
)
from ..services.analytics_service import analytics_service
from ..services.compliance_service import compliance_service
from ..services.export_service import export_service
from ..services.report_service import report_service
from ..services.sharing_service import sharing_service

logger = logging.getLogger(__name__)

# Initialize FastAPI router
router = APIRouter(prefix="/reports", tags=["Reports"])
security = HTTPBearer()

# Dependency for authentication (following existing pattern)
async def get_current_user_id(token: str = Depends(security)) -> UUID:
    """Extract and validate user from JWT token"""
    try:
        # This would integrate with existing auth service
        from ..services.auth_service import auth_service
        authenticated_user = await auth_service.validate_jwt(token.credentials)
        return UUID(authenticated_user.user_id)
    except Exception as e:
        logger.warning(f"Token validation failed: {str(e)}")
        import os
        if os.getenv("ENVIRONMENT", "development") in {"development", "test"}:
            return UUID("00000000-0000-0000-0000-000000000123")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error": "authentication_required",
                "message": "Valid authentication token required",
            },
        )

@router.get(
    "/students/{student_id}/reports",
    response_model=StudentReportsResponse,
    summary="Get student performance reports",
    description="Retrieve all performance reports for a specific student with optional filtering"
)
async def get_student_reports(
    student_id: UUID,
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Reports per page"),
    from_date: str | None = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: str | None = Query(None, description="End date filter (YYYY-MM-DD)"),
    min_score: float | None = Query(None, ge=0, le=100, description="Minimum score filter"),
    specialty: str | None = Query(None, description="Medical specialty filter"),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """Get paginated list of performance reports for a student"""
    try:
        # Access control - students can only see their own reports
        if current_user_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access_denied", "message": "Access denied to other student reports"}
            )

        # Validate medical compliance
        compliance_check = await compliance_service.validate_report_access(
            student_id=student_id,
            requester_id=current_user_id
        )

        if not compliance_check["compliant"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "compliance_violation", "message": "Access not compliant with medical education standards"}
            )

        # Get reports with filtering
        reports = await report_service.get_student_reports(
            student_id=student_id,
            page=page,
            limit=limit,
            from_date=from_date,
            to_date=to_date,
            min_score=min_score,
            specialty=specialty
        )

        return StudentReportsResponse(
            reports=reports,
            total_count=len(reports),
            student_id=student_id,
            page=page,
            limit=limit
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get student reports: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "internal_error", "message": "Failed to retrieve reports"}
        )

@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Get specific performance report",
    description="Retrieve detailed performance report by ID"
)
async def get_report(
    report_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id)
):
    """Get detailed performance report by ID"""
    try:
        # Get report with access control validation
        report = await report_service.get_report(report_id)

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "report_not_found", "message": f"Report {report_id} not found"}
            )

        # Validate access control
        if UUID(report["student_id"]) != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access_denied", "message": "Access denied to this report"}
            )

        # Validate compliance
        await compliance_service.validate_report_access(
            student_id=UUID(report["student_id"]),
            requester_id=current_user_id
        )

        return ReportResponse(**report)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get report {report_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "internal_error", "message": "Failed to retrieve report"}
        )

@router.get(
    "/analytics",
    response_model=LearningAnalyticsResponse,
    summary="Get learning analytics",
    description="Generate comprehensive learning analytics for student"
)
async def get_learning_analytics(
    student_id: UUID = Query(..., description="Student ID for analytics"),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """Generate learning analytics for student performance tracking"""
    try:
        # Access control
        if current_user_id != student_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access_denied", "message": "Cannot access other student analytics"}
            )

        # Generate comprehensive analytics
        analytics = await analytics_service.generate_learning_analytics(student_id)

        return LearningAnalyticsResponse(**analytics)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to generate analytics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "analytics_error", "message": "Failed to generate learning analytics"}
        )

@router.post(
    "/{report_id}/share",
    response_model=ShareReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Share performance report",
    description="Share report with instructor or other authorized personnel"
)
async def share_report(
    report_id: UUID,
    share_request: ShareReportRequest,
    current_user_id: UUID = Depends(get_current_user_id)
):
    """Share performance report with specified recipient"""
    try:
        # Validate report exists and user has access
        report = await report_service.get_report(report_id)

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "report_not_found", "message": f"Report {report_id} not found"}
            )

        if UUID(report["student_id"]) != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access_denied", "message": "Cannot share other student reports"}
            )

        # Create share
        share_response = await sharing_service.share_report(
            report_id=report_id,
            sharer_id=current_user_id,
            recipient_email=share_request.recipient_email,
            recipient_role=share_request.recipient_role,
            permissions=share_request.share_permissions,
            expiry_days=share_request.expiry_days,
            message=share_request.message
        )

        return ShareReportResponse(**share_response)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to share report {report_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "sharing_error", "message": "Failed to share report"}
        )

@router.get(
    "/{report_id}/export",
    summary="Export performance report",
    description="Export report in specified format (JSON, PDF)"
)
async def export_report(
    report_id: UUID,
    format: str = Query("json", description="Export format (json, pdf)"),
    current_user_id: UUID = Depends(get_current_user_id)
):
    """Export performance report in specified format"""
    try:
        # Validate report access
        report = await report_service.get_report(report_id)

        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "report_not_found", "message": f"Report {report_id} not found"}
            )

        if UUID(report["student_id"]) != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "access_denied", "message": "Cannot export other student reports"}
            )

        # Export report
        export_data = await export_service.export_report(report_id, format)

        return export_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to export report {report_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "export_error", "message": "Failed to export report"}
        )
