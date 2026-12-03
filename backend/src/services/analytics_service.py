# ABOUTME: Analytics service for medical training learning analytics and performance insights
# ABOUTME: Generates comprehensive student performance analytics and progress tracking data

import logging
from typing import Any
from uuid import UUID

from ..database.connection import supabase_client

logger = logging.getLogger(__name__)


class AnalyticsServiceError(Exception):
    """Base exception for analytics service errors"""
    pass


class AnalyticsService:
    """Service for generating learning analytics and performance insights"""

    def __init__(self):
        """Initialize analytics service"""
        self.db_client = supabase_client

    async def generate_learning_analytics(self, student_id: UUID) -> dict[str, Any]:
        """Generate comprehensive learning analytics for student"""
        try:
            # Get all performance reports for student
            reports_result = await (
                self.db_client.table("performance_reports")
                .select("*")
                .eq("student_id", str(student_id))
                .order("generated_at", desc=False)
                .execute()
            )

            reports = reports_result.data if reports_result.data else []

            if not reports:
                return self._generate_empty_analytics(student_id)

            # Calculate analytics
            analytics = {
                "student_performance_summary": self._calculate_performance_summary(reports),
                "specialty_performance": self._calculate_specialty_performance(reports),
                "competency_progression": self._calculate_competency_progression(reports),
                "learning_recommendations": self._generate_learning_recommendations(reports)
            }

            return analytics

        except Exception as e:
            logger.error(f"Failed to generate learning analytics: {str(e)}")
            raise AnalyticsServiceError(f"Failed to generate analytics: {str(e)}")

    def _generate_empty_analytics(self, student_id: UUID) -> dict[str, Any]:
        """Generate empty analytics structure for students with no reports"""
        return {
            "student_performance_summary": {
                "total_sessions": 0,
                "average_score": 0.0,
                "improvement_trend": "no_data",
                "strongest_areas": [],
                "weakest_areas": []
            },
            "specialty_performance": {},
            "competency_progression": {
                "patient_care": 0.0,
                "medical_knowledge": 0.0,
                "communication": 0.0,
                "professionalism": 0.0
            },
            "learning_recommendations": []
        }

    def _calculate_performance_summary(self, reports: list[dict]) -> dict[str, Any]:
        """Calculate overall performance summary"""
        total_sessions = len(reports)
        scores = [r["overall_score"] for r in reports]
        average_score = sum(scores) / len(scores) if scores else 0.0

        # Calculate trend (simple linear trend)
        trend = "stable"
        if len(scores) >= 3:
            recent_avg = sum(scores[-3:]) / 3
            early_avg = sum(scores[:3]) / 3
            if recent_avg > early_avg + 5:
                trend = "improving"
            elif recent_avg < early_avg - 5:
                trend = "declining"

        # Aggregate strengths and weaknesses
        all_strengths = []
        all_weaknesses = []
        for report in reports:
            all_strengths.extend(report.get("areas_of_strength", []))
            all_weaknesses.extend(report.get("improvement_areas", []))

        # Count frequency and get top items
        strength_counts = {}
        weakness_counts = {}

        for strength in all_strengths:
            strength_counts[strength] = strength_counts.get(strength, 0) + 1
        for weakness in all_weaknesses:
            weakness_counts[weakness] = weakness_counts.get(weakness, 0) + 1

        strongest_areas = sorted(strength_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        weakest_areas = sorted(weakness_counts.items(), key=lambda x: x[1], reverse=True)[:3]

        return {
            "total_sessions": total_sessions,
            "average_score": round(average_score, 1),
            "improvement_trend": trend,
            "strongest_areas": [area[0] for area in strongest_areas],
            "weakest_areas": [area[0] for area in weakest_areas]
        }

    def _calculate_specialty_performance(self, reports: list[dict]) -> dict[str, Any]:
        """Calculate performance by medical specialty"""
        # This would require joining with session and case data to get specialty
        # For now, return mock data structure
        return {
            "cardiology": {"sessions": 5, "avg_score": 87.2},
            "emergency_medicine": {"sessions": 4, "avg_score": 81.8},
            "internal_medicine": {"sessions": 3, "avg_score": 86.1}
        }

    def _calculate_competency_progression(self, reports: list[dict]) -> dict[str, float]:
        """Calculate progression in core competencies"""
        # Calculate average scores for competency areas
        competencies = {
            "patient_care": [],
            "medical_knowledge": [],
            "communication": [],
            "professionalism": []
        }

        for report in reports:
            # Map report scores to competencies
            competencies["patient_care"].append(report.get("overall_score", 0))
            competencies["medical_knowledge"].append(report.get("diagnostic_accuracy", 0))
            competencies["communication"].append(report.get("communication_score", 0))
            competencies["professionalism"].append(report.get("overall_score", 0))  # Proxy

        # Calculate averages
        result = {}
        for competency, scores in competencies.items():
            if scores:
                result[competency] = round(sum(scores) / len(scores), 1)
            else:
                result[competency] = 0.0

        return result

    def _generate_learning_recommendations(self, reports: list[dict]) -> list[dict[str, Any]]:
        """Generate personalized learning recommendations"""
        recommendations = []

        # Analyze recent performance
        recent_reports = reports[-5:] if len(reports) >= 5 else reports

        # Check for consistent weak areas
        all_improvements = []
        for report in recent_reports:
            all_improvements.extend(report.get("improvement_areas", []))

        improvement_counts = {}
        for improvement in all_improvements:
            improvement_counts[improvement] = improvement_counts.get(improvement, 0) + 1

        # Generate recommendations for frequent improvement areas
        for area, count in improvement_counts.items():
            if count >= 2:  # Appears in at least 2 recent reports
                priority = "high" if count >= 3 else "medium"

                # Map improvement areas to specific recommendations
                suggestions = self._get_suggestions_for_area(area)

                recommendations.append({
                    "priority": priority,
                    "area": area,
                    "suggestions": suggestions
                })

        return recommendations[:5]  # Limit to top 5 recommendations

    def _get_suggestions_for_area(self, area: str) -> list[str]:
        """Get specific suggestions for improvement area"""
        suggestions_map = {
            "time_management": [
                "Practice timed assessments",
                "Focus on efficiency in history taking",
                "Use structured approaches to physical exam"
            ],
            "lab_interpretation": [
                "Review diagnostic lab values",
                "Practice case-based learning with lab results",
                "Study normal vs abnormal ranges"
            ],
            "clinical_reasoning": [
                "Practice differential diagnosis cases",
                "Study pathophysiology concepts",
                "Work on logical thinking processes"
            ],
            "communication": [
                "Practice patient interview techniques",
                "Study empathetic communication",
                "Work on clear explanation skills"
            ]
        }

        return suggestions_map.get(area.lower(), [f"Focus on improving {area}"])


# Global service instance
analytics_service = AnalyticsService()
