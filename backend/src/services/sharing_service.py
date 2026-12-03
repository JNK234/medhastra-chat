# ABOUTME: Sharing service for medical training report sharing and collaboration
# ABOUTME: Handles secure sharing of performance reports with instructors and authorized personnel

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from ..database.connection import supabase_client

logger = logging.getLogger(__name__)


class SharingServiceError(Exception):
    """Base exception for sharing service errors"""
    pass


class SharingService:
    """Service for managing report sharing and collaboration"""

    def __init__(self):
        """Initialize sharing service"""
        self.db_client = supabase_client
        self.base_url = "https://medhastra.edu"  # Would come from config

    async def share_report(
        self,
        report_id: UUID,
        sharer_id: UUID,
        recipient_email: str,
        recipient_role: str,
        permissions: list[str],
        expiry_days: int = 30,
        message: str | None = None
    ) -> dict[str, Any]:
        """Create a secure share link for a performance report"""
        try:
            share_id = uuid4()
            share_token = str(uuid4())  # In production, use more secure token generation
            expires_at = datetime.utcnow() + timedelta(days=expiry_days)

            # Create share record
            share_data = {
                "id": str(share_id),
                "report_id": str(report_id),
                "sharer_id": str(sharer_id),
                "recipient_email": recipient_email,
                "recipient_role": recipient_role,
                "permissions": permissions,
                "share_token": share_token,
                "expires_at": expires_at.isoformat(),
                "message": message,
                "created_at": datetime.utcnow().isoformat(),
                "accessed_count": 0,
                "status": "active"
            }

            # Store in database
            result = await (
                self.db_client.table("report_shares")
                .insert(share_data)
                .execute()
            )

            if not result.data:
                raise SharingServiceError("Failed to create share record")

            # Generate share link
            share_link = f"{self.base_url}/shared/reports/{share_token}"

            # Send notification email (would be implemented)
            await self._send_share_notification(
                recipient_email=recipient_email,
                sharer_id=sharer_id,
                share_link=share_link,
                message=message
            )

            return {
                "share_id": str(share_id),
                "report_id": str(report_id),
                "shared_with": recipient_email,
                "share_link": share_link,
                "expires_at": expires_at.isoformat(),
                "created_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"Failed to share report: {str(e)}")
            raise SharingServiceError(f"Failed to share report: {str(e)}")

    async def get_shared_report(self, share_token: str) -> dict[str, Any] | None:
        """Access shared report via share token"""
        try:
            # Get share record
            result = await (
                self.db_client.table("report_shares")
                .select("*, reports!inner(*)")
                .eq("share_token", share_token)
                .eq("status", "active")
                .single()
                .execute()
            )

            if not result.data:
                return None

            share = result.data

            # Check expiry
            expires_at = datetime.fromisoformat(share["expires_at"])
            if datetime.utcnow() > expires_at:
                await self._deactivate_share(share["id"])
                return None

            # Update access count
            await (
                self.db_client.table("report_shares")
                .update({"accessed_count": share["accessed_count"] + 1})
                .eq("id", share["id"])
                .execute()
            )

            return {
                "report": share["reports"],
                "share_info": {
                    "permissions": share["permissions"],
                    "expires_at": share["expires_at"],
                    "message": share["message"]
                }
            }

        except Exception as e:
            logger.error(f"Failed to access shared report: {str(e)}")
            raise SharingServiceError(f"Failed to access shared report: {str(e)}")

    async def revoke_share(self, share_id: UUID, revoker_id: UUID) -> bool:
        """Revoke access to shared report"""
        try:
            # Verify revoker has permission
            result = await (
                self.db_client.table("report_shares")
                .select("sharer_id")
                .eq("id", str(share_id))
                .single()
                .execute()
            )

            if not result.data or result.data["sharer_id"] != str(revoker_id):
                raise SharingServiceError("Unauthorized to revoke this share")

            # Deactivate share
            await self._deactivate_share(str(share_id))
            return True

        except Exception as e:
            logger.error(f"Failed to revoke share: {str(e)}")
            raise SharingServiceError(f"Failed to revoke share: {str(e)}")

    async def get_user_shares(self, user_id: UUID) -> list[dict[str, Any]]:
        """Get all shares created by user"""
        try:
            result = await (
                self.db_client.table("report_shares")
                .select("*")
                .eq("sharer_id", str(user_id))
                .order("created_at", desc=True)
                .execute()
            )

            return result.data if result.data else []

        except Exception as e:
            logger.error(f"Failed to get user shares: {str(e)}")
            raise SharingServiceError(f"Failed to get user shares: {str(e)}")

    async def _deactivate_share(self, share_id: str) -> None:
        """Deactivate a share (mark as expired/revoked)"""
        await (
            self.db_client.table("report_shares")
            .update({"status": "revoked", "revoked_at": datetime.utcnow().isoformat()})
            .eq("id", share_id)
            .execute()
        )

    async def _send_share_notification(
        self,
        recipient_email: str,
        sharer_id: UUID,
        share_link: str,
        message: str | None
    ) -> None:
        """Send email notification about shared report (mock implementation)"""
        # In production, this would integrate with email service
        logger.info(f"Would send email to {recipient_email} about shared report: {share_link}")
        pass


# Global service instance
sharing_service = SharingService()
