# ABOUTME: Report service for medical training performance report management
# ABOUTME: Handles CRUD operations for performance reports with medical education context

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from ..database.connection import supabase_client
from ..models.performance_report import PerformanceReport

logger = logging.getLogger(__name__)


class ReportServiceError(Exception):
    """Base exception for report service errors"""
    pass


class ReportService:
    """Service for managing medical training performance reports"""

    def __init__(self):
        """Initialize report service"""
        self.db_client = supabase_client

    async def get_student_reports(
        self,
        student_id: UUID,
        page: int = 1,
        limit: int = 10,
        from_date: str | None = None,
        to_date: str | None = None,
        min_score: float | None = None,
        specialty: str | None = None
    ) -> list[dict[str, Any]]:
        """Get paginated list of student performance reports with filtering"""
        try:
            # Build query with filters
            query = (
                self.db_client.table("performance_reports")
                .select("*")
                .eq("student_id", str(student_id))
                .order("generated_at", desc=True)
            )

            # Apply date filters
            if from_date:
                query = query.gte("generated_at", from_date)
            if to_date:
                query = query.lte("generated_at", to_date)

            # Apply score filter
            if min_score is not None:
                query = query.gte("overall_score", min_score)

            # Apply specialty filter (would need join with sessions/cases table)
            if specialty:
                # This would require a more complex query joining with sessions and cases
                pass

            # Apply pagination
            offset = (page - 1) * limit
            query = query.range(offset, offset + limit - 1)

            result = query.execute()

            if result.data:
                return result.data
            else:
                return []

        except Exception as e:
            logger.error(f"Failed to get student reports: {str(e)}")
            raise ReportServiceError(f"Failed to retrieve student reports: {str(e)}")

    async def get_report(self, report_id: UUID) -> dict[str, Any] | None:
        """Get specific performance report by ID"""
        try:
            result = await (
                self.db_client.table("performance_reports")
                .select("*")
                .eq("id", str(report_id))
                .single()
                .execute()
            )

            return result.data if result.data else None

        except Exception as e:
            logger.error(f"Failed to get report {report_id}: {str(e)}")
            raise ReportServiceError(f"Failed to retrieve report: {str(e)}")

    async def create_report(self, report_data: dict[str, Any]) -> PerformanceReport:
        """Create new performance report"""
        try:
            result = await (
                self.db_client.table("performance_reports")
                .insert(report_data)
                .execute()
            )

            if result.data:
                return PerformanceReport(**result.data[0])
            else:
                raise ReportServiceError("Failed to create report - no data returned")

        except Exception as e:
            logger.error(f"Failed to create report: {str(e)}")
            raise ReportServiceError(f"Failed to create report: {str(e)}")

    async def update_report(self, report_id: UUID, updates: dict[str, Any]) -> PerformanceReport:
        """Update existing performance report"""
        try:
            result = await (
                self.db_client.table("performance_reports")
                .update(updates)
                .eq("id", str(report_id))
                .execute()
            )

            if result.data:
                return PerformanceReport(**result.data[0])
            else:
                raise ReportServiceError("Failed to update report - not found")

        except Exception as e:
            logger.error(f"Failed to update report {report_id}: {str(e)}")
            raise ReportServiceError(f"Failed to update report: {str(e)}")

    async def delete_report(self, report_id: UUID) -> bool:
        """Delete performance report (soft delete recommended for medical data)"""
        try:
            # Soft delete by marking as deleted rather than actual deletion
            result = await (
                self.db_client.table("performance_reports")
                .update({"deleted_at": datetime.utcnow().isoformat()})
                .eq("id", str(report_id))
                .execute()
            )

            return bool(result.data)

        except Exception as e:
            logger.error(f"Failed to delete report {report_id}: {str(e)}")
            raise ReportServiceError(f"Failed to delete report: {str(e)}")

    async def get_reports_by_session(self, session_id: UUID) -> list[dict[str, Any]]:
        """Get all reports for a specific training session"""
        try:
            result = await (
                self.db_client.table("performance_reports")
                .select("*")
                .eq("session_id", str(session_id))
                .execute()
            )

            return result.data if result.data else []

        except Exception as e:
            logger.error(f"Failed to get reports for session {session_id}: {str(e)}")
            raise ReportServiceError(f"Failed to retrieve session reports: {str(e)}")


# Global service instance
report_service = ReportService()
