# ABOUTME: Export service for medical training report export functionality
# ABOUTME: Handles export of performance reports in various formats (JSON, PDF, etc.)

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from ..database.connection import supabase_client
from .report_service import report_service

logger = logging.getLogger(__name__)


class ExportServiceError(Exception):
    """Base exception for export service errors"""
    pass


class ExportService:
    """Service for exporting performance reports in various formats"""

    def __init__(self):
        """Initialize export service"""
        self.db_client = supabase_client
        self.supported_formats = ["json", "pdf"]

    async def export_report(self, report_id: UUID, format: str) -> dict[str, Any]:
        """Export performance report in specified format"""
        try:
            if format.lower() not in self.supported_formats:
                raise ExportServiceError(f"Unsupported format: {format}. Supported: {self.supported_formats}")

            # Get report data
            report = await report_service.get_report(report_id)
            if not report:
                raise ExportServiceError(f"Report {report_id} not found")

            # Export based on format
            if format.lower() == "json":
                return await self._export_json(report)
            elif format.lower() == "pdf":
                return await self._export_pdf(report)
            else:
                raise ExportServiceError(f"Format {format} not implemented")

        except Exception as e:
            logger.error(f"Failed to export report {report_id}: {str(e)}")
            raise ExportServiceError(f"Failed to export report: {str(e)}")

    async def _export_json(self, report: dict[str, Any]) -> dict[str, Any]:
        """Export report as JSON format"""
        try:
            # Clean and format report data for export
            export_data = {
                "format": "json",
                "report_data": {
                    "id": report["id"],
                    "session_id": report["session_id"],
                    "student_id": report["student_id"],
                    "overall_score": report["overall_score"],
                    "diagnostic_accuracy": report["diagnostic_accuracy"],
                    "communication_score": report["communication_score"],
                    "time_efficiency": report["time_efficiency"],
                    "phase_scores": report.get("phase_scores", {}),
                    "areas_of_strength": report["areas_of_strength"],
                    "improvement_areas": report["improvement_areas"],
                    "learning_recommendations": report["learning_recommendations"],
                    "detailed_feedback": report.get("detailed_feedback", {}),
                    "generated_at": report["generated_at"]
                },
                "export_metadata": {
                    "exported_at": datetime.utcnow().isoformat(),
                    "format": "json",
                    "version": "1.0"
                }
            }

            return export_data

        except Exception as e:
            logger.error(f"Failed to export JSON: {str(e)}")
            raise ExportServiceError(f"Failed to export as JSON: {str(e)}")

    async def _export_pdf(self, report: dict[str, Any]) -> dict[str, Any]:
        """Export report as PDF format (mock implementation)"""
        try:
            # In production, this would use a PDF generation library
            # For now, return mock PDF export data

            pdf_content = self._generate_pdf_content(report)

            export_data = {
                "format": "pdf",
                "content_type": "application/pdf",
                "filename": f"performance_report_{report['id']}.pdf",
                "content": pdf_content,  # Base64 encoded PDF content
                "exported_at": datetime.utcnow().isoformat()
            }

            return export_data

        except Exception as e:
            logger.error(f"Failed to export PDF: {str(e)}")
            raise ExportServiceError(f"Failed to export as PDF: {str(e)}")

    def _generate_pdf_content(self, report: dict[str, Any]) -> str:
        """Generate PDF content (mock implementation)"""
        # In production, this would use libraries like reportlab, weasyprint, etc.
        # Return mock base64 encoded PDF content
        return "JVBERi0xLjQKJYHhiOqGjb3R1bnRzIGkAAA..."  # Mock PDF content

    async def get_export_history(self, user_id: UUID) -> list[dict[str, Any]]:
        """Get export history for user"""
        try:
            # In production, this would track export history in database
            # Return mock export history
            return [
                {
                    "export_id": "export-123",
                    "report_id": "report-456",
                    "format": "json",
                    "exported_at": datetime.utcnow().isoformat(),
                    "status": "completed"
                }
            ]

        except Exception as e:
            logger.error(f"Failed to get export history: {str(e)}")
            raise ExportServiceError(f"Failed to get export history: {str(e)}")

    async def bulk_export_reports(
        self,
        report_ids: list[UUID],
        format: str,
        user_id: UUID
    ) -> dict[str, Any]:
        """Export multiple reports in single archive"""
        try:
            if format.lower() not in self.supported_formats:
                raise ExportServiceError(f"Unsupported format: {format}")

            # Export individual reports
            exports = []
            for report_id in report_ids:
                try:
                    export_data = await self.export_report(report_id, format)
                    exports.append(export_data)
                except Exception as e:
                    logger.warning(f"Failed to export report {report_id}: {str(e)}")
                    continue

            # Create bulk export package
            bulk_export = {
                "bulk_export_id": str(UUID()),
                "format": format,
                "total_reports": len(report_ids),
                "successful_exports": len(exports),
                "exports": exports,
                "exported_at": datetime.utcnow().isoformat(),
                "exported_by": str(user_id)
            }

            return bulk_export

        except Exception as e:
            logger.error(f"Failed to bulk export reports: {str(e)}")
            raise ExportServiceError(f"Failed to bulk export: {str(e)}")


# Global service instance
export_service = ExportService()
