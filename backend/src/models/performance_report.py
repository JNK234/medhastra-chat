# ABOUTME: PerformanceReport entity model for detailed student assessment
# ABOUTME: Analyzes student performance with phase-by-phase scoring and recommendations

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class PerformanceReport(BaseModel):
    """Detailed analysis of student performance in a training session"""

    id: UUID = Field(default_factory=uuid4, description="Unique report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student who completed the session")
    overall_score: float = Field(
        ..., ge=0, le=100, description="Overall session score (0-100)"
    )
    phase_scores: dict[str, float] = Field(..., description="Score per training phase")
    diagnostic_accuracy: float = Field(
        ..., ge=0, le=100, description="Accuracy of diagnosis (0-100)"
    )
    communication_score: float = Field(
        ..., ge=0, le=100, description="Communication quality (0-100)"
    )
    time_efficiency: float = Field(
        ..., ge=0, le=100, description="Time management score (0-100)"
    )
    areas_of_strength: list[str] = Field(
        ..., min_items=1, description="Identified strong points"
    )
    improvement_areas: list[str] = Field(
        ..., min_items=1, description="Areas needing work"
    )
    learning_recommendations: list[str] = Field(
        ..., min_items=1, description="Suggested next steps"
    )
    detailed_feedback: dict[str, Any] = Field(
        ..., description="Phase-by-phase analysis"
    )
    generated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Report generation timestamp"
    )

    @validator("phase_scores")
    def validate_phase_scores(cls, v):
        """Validate phase scores are within valid range"""
        valid_phases = [
            "history",
            "review_systems",
            "physical_exam",
            "differential",
            "lab_orders",
            "assessment",
            "treatment",
        ]
        for phase, score in v.items():
            if phase not in valid_phases:
                raise ValueError(f"Invalid phase: {phase}")
            if not 0 <= score <= 100:
                raise ValueError(f"Score for {phase} must be between 0 and 100")
        return v

    @validator("areas_of_strength")
    def validate_strengths(cls, v):
        """Validate at least one strength is identified"""
        if not v or len(v) == 0:
            raise ValueError("At least one area of strength must be identified")
        return [area.strip() for area in v if area.strip()]

    @validator("improvement_areas")
    def validate_improvements(cls, v):
        """Validate at least one improvement area is identified"""
        if not v or len(v) == 0:
            raise ValueError("At least one improvement area must be identified")
        return [area.strip() for area in v if area.strip()]

    @validator("learning_recommendations")
    def validate_recommendations(cls, v):
        """Validate learning recommendations are provided"""
        if not v or len(v) == 0:
            raise ValueError("At least one learning recommendation must be provided")
        return [rec.strip() for rec in v if rec.strip()]

    def calculate_composite_score(self) -> float:
        """Calculate weighted composite score from individual metrics"""
        weights = {
            "overall_score": 0.4,
            "diagnostic_accuracy": 0.3,
            "communication_score": 0.2,
            "time_efficiency": 0.1,
        }

        return (
            self.overall_score * weights["overall_score"]
            + self.diagnostic_accuracy * weights["diagnostic_accuracy"]
            + self.communication_score * weights["communication_score"]
            + self.time_efficiency * weights["time_efficiency"]
        )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class PerformanceReportCreate(BaseModel):
    """Performance report creation request model"""

    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., ge=0, le=100, description="Overall score")
    phase_scores: dict[str, float] = Field(..., description="Phase-specific scores")
    diagnostic_accuracy: float = Field(
        ..., ge=0, le=100, description="Diagnostic accuracy"
    )
    communication_score: float = Field(
        ..., ge=0, le=100, description="Communication quality"
    )
    time_efficiency: float = Field(..., ge=0, le=100, description="Time efficiency")
    areas_of_strength: list[str] = Field(
        ..., min_items=1, description="Strengths identified"
    )
    improvement_areas: list[str] = Field(
        ..., min_items=1, description="Areas for improvement"
    )
    learning_recommendations: list[str] = Field(
        ..., min_items=1, description="Next steps"
    )
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed analysis")


class PerformanceReportResponse(BaseModel):
    """Performance report response model for API endpoints"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated session")
    student_id: UUID = Field(..., description="Associated student")
    overall_score: float = Field(..., description="Overall score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy")
    communication_score: float = Field(..., description="Communication quality")
    time_efficiency: float = Field(..., description="Time efficiency")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Improvement areas")
    learning_recommendations: list[str] = Field(
        ..., description="Learning recommendations"
    )
    generated_at: datetime = Field(..., description="Generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class PerformanceSummary(BaseModel):
    """Summary performance metrics for dashboard views"""

    student_id: UUID = Field(..., description="Student identifier")
    sessions_completed: int = Field(..., description="Total completed sessions")
    average_overall_score: float = Field(..., description="Average overall score")
    average_diagnostic_accuracy: float = Field(
        ..., description="Average diagnostic accuracy"
    )
    most_common_strengths: list[str] = Field(
        ..., description="Frequently identified strengths"
    )
    most_common_improvements: list[str] = Field(
        ..., description="Frequently identified improvements"
    )
    progress_trend: str = Field(..., description="Improving, declining, or stable")

    class Config:
        json_encoders = {UUID: str}


class PhasePerformance(BaseModel):
    """Performance analysis for a specific training phase"""

    phase_name: str = Field(..., description="Training phase name")
    average_score: float = Field(..., description="Average score for this phase")
    completion_rate: float = Field(
        ..., description="Percentage who complete this phase"
    )
    common_mistakes: list[str] = Field(..., description="Frequently occurring errors")
    improvement_tips: list[str] = Field(..., description="Tips for better performance")
