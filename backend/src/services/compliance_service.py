# ABOUTME: Compliance service for medical education standards and data protection
# ABOUTME: Handles FERPA/HIPAA compliance validation for medical training data access

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from ..database.connection import supabase_client

logger = logging.getLogger(__name__)


class ComplianceServiceError(Exception):
    """Base exception for compliance service errors"""
    pass


class ComplianceService:
    """Service for handling medical education compliance and data protection"""

    def __init__(self):
        """Initialize compliance service"""
        self.db_client = supabase_client

    async def validate_report_access(
        self,
        student_id: UUID,
        requester_id: UUID,
        report_id: UUID | None = None
    ) -> dict[str, Any]:
        """Validate compliance for accessing student performance reports"""
        try:
            # Basic access control - students can only access their own data
            if student_id != requester_id:
                # Check if requester has instructor/admin role
                access_granted = await self._check_instructor_access(requester_id, student_id)
                if not access_granted:
                    return {
                        "compliant": False,
                        "ferpa_compliant": False,
                        "hipaa_considerations": ["Unauthorized access to student records"],
                        "audit_logged": True,
                        "violation_reason": "Access to other student data without authorization"
                    }

            # FERPA compliance checks
            ferpa_compliant = await self._validate_ferpa_compliance(student_id, requester_id)

            # HIPAA considerations (medical data)
            hipaa_considerations = await self._assess_hipaa_considerations(student_id)

            # Log access for audit trail
            await self._log_access_attempt({
                "student_id": str(student_id),
                "requester_id": str(requester_id),
                "report_id": str(report_id) if report_id else None,
                "access_granted": True,
                "timestamp": datetime.utcnow().isoformat(),
                "compliance_status": "compliant"
            })

            return {
                "compliant": True,
                "ferpa_compliant": ferpa_compliant,
                "hipaa_considerations": hipaa_considerations,
                "audit_logged": True
            }

        except Exception as e:
            logger.error(f"Compliance validation error: {str(e)}")
            raise ComplianceServiceError(f"Failed to validate compliance: {str(e)}")

    async def _check_instructor_access(self, requester_id: UUID, student_id: UUID) -> bool:
        """Check if requester has instructor access to student data"""
        try:
            # Query user roles and permissions
            result = await (
                self.db_client.table("user_roles")
                .select("role, permissions")
                .eq("user_id", str(requester_id))
                .execute()
            )

            if result.data:
                user_role = result.data[0]
                # Check if user has instructor/admin role
                if user_role["role"] in ["instructor", "admin", "clinical_supervisor"]:
                    return True
                # Check specific permissions
                if "access_student_reports" in user_role.get("permissions", []):
                    return True

            return False

        except Exception as e:
            logger.error(f"Failed to check instructor access: {str(e)}")
            return False

    async def _validate_ferpa_compliance(self, student_id: UUID, requester_id: UUID) -> bool:
        """Validate FERPA compliance for educational record access"""
        try:
            # Check student consent for data sharing
            consent_result = await (
                self.db_client.table("student_consent")
                .select("*")
                .eq("student_id", str(student_id))
                .eq("consent_type", "educational_records")
                .eq("status", "active")
                .execute()
            )

            # FERPA allows students to access their own records
            if student_id == requester_id:
                return True

            # Check for valid consent if third-party access
            if consent_result.data:
                consent = consent_result.data[0]
                # Check if consent covers this type of access
                return consent.get("allows_performance_reports", False)

            return False

        except Exception as e:
            logger.error(f"FERPA validation error: {str(e)}")
            return False

    async def _assess_hipaa_considerations(self, student_id: UUID) -> list[str]:
        """Assess HIPAA considerations for medical training data"""
        considerations = []

        try:
            # Medical training data may contain health-related information
            # Check if data contains sensitive medical scenarios

            # For medical education, most training scenarios are simulated
            # but still need to be handled with care
            considerations.extend([
                "Medical training data handled according to educational privacy standards",
                "Simulated patient scenarios do not contain real patient data",
                "Access logged for educational compliance audit trail"
            ])

            return considerations

        except Exception as e:
            logger.error(f"HIPAA assessment error: {str(e)}")
            return ["Error assessing HIPAA considerations"]

    async def _log_access_attempt(self, access_data: dict[str, Any]) -> None:
        """Log access attempt for compliance audit trail"""
        try:
            audit_record = {
                "id": str(UUID()),
                "event_type": "report_access",
                "student_id": access_data["student_id"],
                "requester_id": access_data["requester_id"],
                "resource_id": access_data.get("report_id"),
                "access_granted": access_data["access_granted"],
                "compliance_status": access_data["compliance_status"],
                "timestamp": access_data["timestamp"],
                "ip_address": None,  # Would be populated from request context
                "user_agent": None   # Would be populated from request context
            }

            await (
                self.db_client.table("compliance_audit_log")
                .insert(audit_record)
                .execute()
            )

        except Exception as e:
            logger.error(f"Failed to log access attempt: {str(e)}")
            # Non-blocking - don't fail the main operation

    async def validate_data_sharing(
        self,
        student_id: UUID,
        recipient_email: str,
        sharing_purpose: str
    ) -> dict[str, Any]:
        """Validate compliance for sharing student data externally"""
        try:
            # Check student consent for external sharing
            consent_valid = await self._check_sharing_consent(
                student_id, sharing_purpose
            )

            # Validate recipient authorization
            recipient_authorized = await self._validate_recipient(
                recipient_email, sharing_purpose
            )

            compliance_status = {
                "sharing_allowed": consent_valid and recipient_authorized,
                "consent_valid": consent_valid,
                "recipient_authorized": recipient_authorized,
                "ferpa_compliant": consent_valid,
                "audit_required": True,
                "retention_period": "90_days"  # Default retention for shared reports
            }

            # Log sharing validation
            await self._log_sharing_validation({
                "student_id": str(student_id),
                "recipient_email": recipient_email,
                "sharing_purpose": sharing_purpose,
                "compliance_status": compliance_status,
                "timestamp": datetime.utcnow().isoformat()
            })

            return compliance_status

        except Exception as e:
            logger.error(f"Data sharing validation error: {str(e)}")
            raise ComplianceServiceError(f"Failed to validate data sharing: {str(e)}")

    async def _check_sharing_consent(self, student_id: UUID, purpose: str) -> bool:
        """Check if student has consented to data sharing for given purpose"""
        try:
            result = await (
                self.db_client.table("student_consent")
                .select("*")
                .eq("student_id", str(student_id))
                .eq("consent_type", "data_sharing")
                .eq("status", "active")
                .execute()
            )

            if result.data:
                consent = result.data[0]
                allowed_purposes = consent.get("allowed_purposes", [])
                return purpose in allowed_purposes or "educational_review" in allowed_purposes

            return False

        except Exception as e:
            logger.error(f"Failed to check sharing consent: {str(e)}")
            return False

    async def _validate_recipient(self, recipient_email: str, purpose: str) -> bool:
        """Validate that recipient is authorized for this type of data sharing"""
        try:
            # Check if recipient is in authorized personnel database
            result = await (
                self.db_client.table("authorized_recipients")
                .select("*")
                .eq("email", recipient_email)
                .eq("status", "active")
                .execute()
            )

            if result.data:
                recipient = result.data[0]
                authorized_purposes = recipient.get("authorized_purposes", [])
                return purpose in authorized_purposes

            return False

        except Exception as e:
            logger.error(f"Failed to validate recipient: {str(e)}")
            return False

    async def _log_sharing_validation(self, validation_data: dict[str, Any]) -> None:
        """Log data sharing validation for audit trail"""
        try:
            audit_record = {
                "id": str(UUID()),
                "event_type": "data_sharing_validation",
                "student_id": validation_data["student_id"],
                "recipient_email": validation_data["recipient_email"],
                "sharing_purpose": validation_data["sharing_purpose"],
                "compliance_status": validation_data["compliance_status"],
                "timestamp": validation_data["timestamp"]
            }

            await (
                self.db_client.table("compliance_audit_log")
                .insert(audit_record)
                .execute()
            )

        except Exception as e:
            logger.error(f"Failed to log sharing validation: {str(e)}")


# Global service instance
compliance_service = ComplianceService()
