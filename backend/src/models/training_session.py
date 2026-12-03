# ABOUTME: TrainingSession entity model for individual practice sessions
# ABOUTME: Tracks student progress through AI agent interactions and case phases

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class SessionType(str, Enum):
    """Training session types"""

    PRACTICE = "practice"
    ASSESSMENT = "assessment"
    RETRY = "retry"


class TrainingPhase(str, Enum):
    """Sequential phases in medical training workflow"""

    HISTORY = "history"
    REVIEW_SYSTEMS = "review_systems"
    PHYSICAL_EXAM = "physical_exam"
    DIFFERENTIAL = "differential"
    LAB_ORDERS = "lab_orders"
    ASSESSMENT = "assessment"
    TREATMENT = "treatment"


class SessionState(str, Enum):
    """Training session states"""

    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REPORTED = "reported"


class TrainingSession(BaseModel):
    """Individual practice session between student and AI agents"""

    id: UUID = Field(default_factory=uuid4, description="Unique session identifier")
    student_id: UUID = Field(..., description="Associated student")
    case_id: UUID = Field(..., description="Medical case being practiced")
    session_type: SessionType = Field(
        default=SessionType.PRACTICE, description="Type of training session"
    )
    current_phase: TrainingPhase = Field(
        default=TrainingPhase.HISTORY, description="Current workflow phase"
    )
    phase_progress: dict[str, Any] = Field(
        default_factory=dict, description="Completion status per phase"
    )
    started_at: datetime = Field(
        default_factory=datetime.utcnow, description="Session start time"
    )
    completed_at: datetime | None = Field(None, description="Session completion time")
    total_duration: int | None = Field(
        None, ge=0, description="Session duration in minutes"
    )
    session_state: dict[str, Any] = Field(
        default_factory=dict, description="Conversation state and agent memory"
    )
    student_responses: list[dict[str, Any]] = Field(
        default_factory=list, description="All student inputs with timestamps"
    )
    agent_interactions: list[dict[str, Any]] = Field(
        default_factory=list, description="All agent responses with context"
    )
    final_score: float | None = Field(
        None, ge=0, le=100, description="Overall session score (0-100)"
    )
    is_completed: bool = Field(default=False, description="Session completion status")

    @validator("phase_progress")
    def validate_phase_progress(cls, v):
        """Validate phase progress structure"""
        valid_phases = [phase.value for phase in TrainingPhase]
        for phase in v.keys():
            if phase not in valid_phases:
                raise ValueError(f"Invalid phase: {phase}")
        return v

    @validator("total_duration")
    def validate_duration_if_completed(cls, v, values):
        """Validate duration is set when session is completed"""
        if values.get("is_completed", False) and v is None:
            raise ValueError("Duration must be set for completed sessions")
        return v

    @validator("completed_at")
    def validate_completion_time(cls, v, values):
        """Validate completion time consistency"""
        if v and values.get("started_at"):
            if v <= values["started_at"]:
                raise ValueError("Completion time must be after start time")
        if values.get("is_completed", False) and v is None:
            raise ValueError("Completion time required for completed sessions")
        return v

    @validator("final_score")
    def validate_final_score_range(cls, v):
        """Validate final score is within valid range"""
        if v is not None and (v < 0 or v > 100):
            raise ValueError("Final score must be between 0 and 100")
        return v

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class TrainingSessionCreate(BaseModel):
    """Training session creation request model"""

    student_id: UUID = Field(..., description="Student starting the session")
    case_id: UUID = Field(..., description="Medical case to practice")
    session_type: SessionType = Field(
        default=SessionType.PRACTICE, description="Session type"
    )


class TrainingSessionUpdate(BaseModel):
    """Training session update request model"""

    current_phase: TrainingPhase | None = Field(
        None, description="Updated current phase"
    )
    phase_progress: dict[str, Any] | None = Field(
        None, description="Updated phase progress"
    )
    session_state: dict[str, Any] | None = Field(
        None, description="Updated conversation state"
    )
    student_responses: list[dict[str, Any]] | None = Field(
        None, description="Updated student responses"
    )
    agent_interactions: list[dict[str, Any]] | None = Field(
        None, description="Updated agent interactions"
    )
    final_score: float | None = Field(
        None, ge=0, le=100, description="Final session score"
    )
    is_completed: bool | None = Field(None, description="Completion status")


class TrainingSessionResponse(BaseModel):
    """Training session response model for API endpoints"""

    id: UUID = Field(..., description="Session identifier")
    student_id: UUID = Field(..., description="Associated student")
    case_id: UUID = Field(..., description="Associated medical case")
    session_type: SessionType = Field(..., description="Session type")
    current_phase: TrainingPhase = Field(..., description="Current phase")
    started_at: datetime = Field(..., description="Session start time")
    completed_at: datetime | None = Field(None, description="Session completion time")
    total_duration: int | None = Field(None, description="Duration in minutes")
    final_score: float | None = Field(None, description="Overall score")
    is_completed: bool = Field(..., description="Completion status")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class SessionProgress(BaseModel):
    """Session progress tracking model"""

    session_id: UUID = Field(..., description="Session identifier")
    current_phase: TrainingPhase = Field(..., description="Current phase")
    phases_completed: list[TrainingPhase] = Field(
        default_factory=list, description="Completed phases"
    )
    progress_percentage: float = Field(
        ..., ge=0, le=100, description="Overall progress percentage"
    )
    time_elapsed: int = Field(..., ge=0, description="Time elapsed in minutes")

    class Config:
        use_enum_values = True
        json_encoders = {UUID: str}


class SessionInteraction(BaseModel):
    """Individual interaction within a training session"""

    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Interaction timestamp"
    )
    agent_type: str = Field(..., description="Type of agent (patient, trainer)")
    message: str = Field(..., description="Interaction message content")
    phase: TrainingPhase = Field(..., description="Phase when interaction occurred")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Additional interaction context"
    )

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}
