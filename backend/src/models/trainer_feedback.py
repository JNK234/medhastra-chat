# ABOUTME: TrainerFeedback entity model for AI trainer guidance and evaluation
# ABOUTME: Structured feedback and educational guidance from trainer AI agent

from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class FeedbackType(str, Enum):
    """Types of trainer feedback"""

    ENCOURAGEMENT = "encouragement"
    CORRECTION = "correction"
    HINT = "hint"
    PHASE_TRANSITION = "phase_transition"


class ResponseQuality(str, Enum):
    """Student response quality assessment"""

    EXCELLENT = "excellent"
    GOOD = "good"
    NEEDS_IMPROVEMENT = "needs_improvement"
    POOR = "poor"


class TrainingPhase(str, Enum):
    """Training phases for feedback context"""

    HISTORY = "history"
    REVIEW_SYSTEMS = "review_systems"
    PHYSICAL_EXAM = "physical_exam"
    DIFFERENTIAL = "differential"
    LAB_ORDERS = "lab_orders"
    ASSESSMENT = "assessment"
    TREATMENT = "treatment"


class TrainerFeedback(BaseModel):
    """Structured guidance and evaluation from trainer AI agent"""

    id: UUID = Field(default_factory=uuid4, description="Unique feedback identifier")
    session_id: UUID = Field(..., description="Associated training session")
    phase: TrainingPhase = Field(
        ..., description="Training phase when feedback was given"
    )
    feedback_type: FeedbackType = Field(..., description="Type of feedback provided")
    content: str = Field(
        ..., min_length=10, max_length=1000, description="Actual feedback message"
    )
    educational_objective: str = Field(
        ..., min_length=5, max_length=200, description="What this feedback teaches"
    )
    student_response_quality: ResponseQuality = Field(
        ..., description="Quality of student response"
    )
    intervention_reason: str = Field(
        ..., min_length=10, max_length=300, description="Why trainer intervened"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Feedback timestamp"
    )

    @validator("content")
    def content_must_be_meaningful(cls, v):
        """Validate feedback content is meaningful"""
        if not v or len(v.strip()) < 10:
            raise ValueError("Feedback content must be at least 10 characters")
        return v.strip()

    @validator("educational_objective")
    def educational_objective_required(cls, v):
        """Validate educational objective is provided"""
        if not v or len(v.strip()) < 5:
            raise ValueError("Educational objective must be at least 5 characters")
        return v.strip()

    @validator("intervention_reason")
    def intervention_reason_required(cls, v):
        """Validate intervention reason is provided"""
        if not v or len(v.strip()) < 10:
            raise ValueError("Intervention reason must be at least 10 characters")
        return v.strip()

    @validator("feedback_type")
    def validate_phase_transition_feedback(cls, v, values):
        """Validate phase transition feedback only occurs at phase boundaries"""
        if v == FeedbackType.PHASE_TRANSITION:
            phase = values.get("phase")
            if phase == TrainingPhase.TREATMENT:
                raise ValueError(
                    "Phase transition feedback cannot occur at final phase"
                )
        return v

    def is_positive_feedback(self) -> bool:
        """Check if feedback is positive/encouraging"""
        return self.feedback_type == FeedbackType.ENCOURAGEMENT

    def is_corrective_feedback(self) -> bool:
        """Check if feedback is corrective/instructional"""
        return self.feedback_type in [FeedbackType.CORRECTION, FeedbackType.HINT]

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class TrainerFeedbackCreate(BaseModel):
    """Trainer feedback creation request model"""

    session_id: UUID = Field(..., description="Associated training session")
    phase: TrainingPhase = Field(..., description="Current training phase")
    feedback_type: FeedbackType = Field(..., description="Type of feedback")
    content: str = Field(
        ..., min_length=10, max_length=1000, description="Feedback message"
    )
    educational_objective: str = Field(
        ..., min_length=5, max_length=200, description="Learning objective"
    )
    student_response_quality: ResponseQuality = Field(
        ..., description="Response quality assessment"
    )
    intervention_reason: str = Field(
        ..., min_length=10, max_length=300, description="Reason for intervention"
    )


class TrainerFeedbackResponse(BaseModel):
    """Trainer feedback response model for API endpoints"""

    id: UUID = Field(..., description="Feedback identifier")
    session_id: UUID = Field(..., description="Associated session")
    phase: TrainingPhase = Field(..., description="Training phase")
    feedback_type: FeedbackType = Field(..., description="Feedback type")
    content: str = Field(..., description="Feedback content")
    educational_objective: str = Field(..., description="Learning objective")
    student_response_quality: ResponseQuality = Field(
        ..., description="Response quality"
    )
    timestamp: datetime = Field(..., description="Feedback timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class FeedbackSummary(BaseModel):
    """Summary of feedback patterns for analytics"""

    session_id: UUID = Field(..., description="Session identifier")
    total_feedback_count: int = Field(..., description="Total feedback given")
    feedback_by_type: dict[str, int] = Field(..., description="Count by feedback type")
    feedback_by_phase: dict[str, int] = Field(
        ..., description="Count by training phase"
    )
    average_response_quality: float = Field(
        ..., description="Average response quality score"
    )
    intervention_frequency: float = Field(..., description="Feedback per minute")

    class Config:
        json_encoders = {UUID: str}


class FeedbackTrend(BaseModel):
    """Feedback trends over multiple sessions"""

    student_id: UUID = Field(..., description="Student identifier")
    sessions_analyzed: int = Field(..., description="Number of sessions in analysis")
    improvement_trajectory: str = Field(
        ..., description="Improving, stable, or declining"
    )
    most_frequent_feedback_types: list[str] = Field(
        ..., description="Common feedback types"
    )
    quality_trend: str = Field(..., description="Response quality trend")
    intervention_trend: str = Field(..., description="Intervention frequency trend")

    class Config:
        json_encoders = {UUID: str}
