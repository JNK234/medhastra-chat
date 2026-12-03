# ABOUTME: Badge and achievement service for rewarding student milestones
# ABOUTME: Manages badges, achievements, and gamification elements for medical training

import logging
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)


class BadgeService:
    """Service for managing badges and achievements in medical training"""

    def __init__(self):
        """Initialize badge service with predefined badge types"""
        self.badges = {
            "first_completion": {
                "id": "first_completion",
                "title": "First Case Completed",
                "description": "Completed first training case",
                "icon": "trophy",
                "category": "milestone",
            },
            "high_scorer": {
                "id": "high_scorer",
                "title": "High Achiever",
                "description": "Scored above 85%",
                "icon": "star",
                "category": "performance",
            },
            "perfect_diagnosis": {
                "id": "perfect_diagnosis",
                "title": "Perfect Diagnosis",
                "description": "100% diagnostic accuracy",
                "icon": "check-circle",
                "category": "medical",
            },
            "communication_expert": {
                "id": "communication_expert",
                "title": "Communication Expert",
                "description": "Excellent patient communication",
                "icon": "chat",
                "category": "soft_skills",
            },
            "time_efficient": {
                "id": "time_efficient",
                "title": "Time Efficient",
                "description": "Completed session under time limit",
                "icon": "clock",
                "category": "efficiency",
            },
        }

    async def award_completion_badges(
        self, session_id: UUID, performance_data: dict[str, Any] = None
    ) -> list[dict[str, Any]]:
        """
        Award badges based on session completion and performance
        
        Args:
            session_id: Completed session ID
            performance_data: Performance metrics from the session
            
        Returns:
            List of awarded badges
        """
        try:
            logger.info(f"Evaluating badges for session {session_id}")

            awarded_badges = []

            # Default performance data if not provided
            if not performance_data:
                performance_data = {"overall_score": 87.5}

            # Check for first completion (would normally check database)
            # For mock, always award first completion
            awarded_badges.append(self.badges["first_completion"])

            # Check for high scorer badge
            overall_score = performance_data.get("overall_score", 0)
            if overall_score >= 85:
                awarded_badges.append(self.badges["high_scorer"])

            # Check for perfect diagnosis
            diagnostic_accuracy = performance_data.get("diagnostic_accuracy", 0)
            if diagnostic_accuracy >= 100:
                awarded_badges.append(self.badges["perfect_diagnosis"])

            # Check for communication excellence
            communication_score = performance_data.get("communication_score", 0)
            if communication_score >= 90:
                awarded_badges.append(self.badges["communication_expert"])

            # Check for time efficiency
            time_efficiency = performance_data.get("time_efficiency", 0)
            if time_efficiency >= 85:
                awarded_badges.append(self.badges["time_efficient"])

            logger.info(f"Awarded {len(awarded_badges)} badges for session {session_id}")
            return awarded_badges

        except Exception as e:
            logger.error(f"Error awarding badges for session {session_id}: {str(e)}")
            return []

    async def get_student_badges(self, student_id: UUID) -> list[dict[str, Any]]:
        """
        Get all badges earned by a student
        
        Args:
            student_id: Student UUID
            
        Returns:
            List of earned badges
        """
        try:
            # Mock implementation - would fetch from database
            logger.info(f"Fetching badges for student {student_id}")
            return []
        except Exception as e:
            logger.error(f"Error fetching badges for student {student_id}: {str(e)}")
            return []


# Global badge service instance
badge_service = BadgeService()
