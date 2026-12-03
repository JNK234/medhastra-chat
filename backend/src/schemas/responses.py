# ABOUTME: Response schemas for Medhastra medical training API endpoints
# ABOUTME: Defines Pydantic models for API response data with proper validation and serialization

from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

from ..models.training_session import TrainingPhase

# Generic type for paginated responses
T = TypeVar("T")


class AgentType(str, Enum):
    """AI agent types in the training system"""

    PATIENT = "patient"
    TRAINER = "trainer"
    STUDENT = "student"


class SessionStatus(str, Enum):
    """Training session status values"""

    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


# Authentication Response Schemas
class AuthResponse(BaseModel):
    """Authentication response with JWT tokens and user info"""

    token: str = Field(..., description="Access JWT token")
    refresh_token: str = Field(..., description="Refresh token for token renewal")
    user: dict[str, Any] = Field(..., description="User profile information")
    expires_at: datetime = Field(..., description="Token expiration timestamp")
    permissions: list[str] = Field(
        default_factory=list, description="User permissions and roles"
    )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class RefreshResponse(BaseModel):
    """Token refresh response"""

    token: str = Field(..., description="New access JWT token")
    expires_at: datetime = Field(..., description="New token expiration timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# Training Session Response Schemas
class SessionResponse(BaseModel):
    """Training session state response"""

    id: UUID = Field(..., description="Unique session identifier")
    student_id: UUID = Field(..., description="Associated student identifier")
    case_id: UUID = Field(..., description="Medical case identifier")
    current_phase: str = Field(..., description="Current training phase")
    is_completed: bool = Field(..., description="Whether session is completed")
    started_at: datetime = Field(..., description="Session start timestamp")
    completed_at: datetime | None = Field(
        None, description="Session completion timestamp"
    )
    phase_progress: dict[str, Any] = Field(
        default_factory=dict, description="Phase progress and completion status"
    )
    session_state: dict[str, Any] = Field(
        default_factory=dict, description="Current session state data"
    )

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class SessionStateResponse(BaseModel):
    """Session GraphState response"""

    current_phase: str = Field(..., description="Current training phase")
    messages: list[dict[str, Any]] = Field(
        default_factory=list, description="Conversation messages"
    )
    case_data: dict[str, Any] = Field(
        default_factory=dict, description="Medical case data"
    )
    phase_progress: dict[str, Any] = Field(
        default_factory=dict, description="Progress through phases"
    )

    class Config:
        use_enum_values = True


class PhaseAdvancementResponse(BaseModel):
    """Response for phase advancement"""

    current_phase: str = Field(..., description="New current phase")
    phase_advanced: bool = Field(
        ..., description="Whether phase was successfully advanced"
    )
    validation_results: dict[str, Any] = Field(
        default_factory=dict, description="Validation check results"
    )

    class Config:
        use_enum_values = True


class CheckpointResponse(BaseModel):
    """Session checkpoint creation response"""

    checkpoint_id: UUID = Field(..., description="Unique checkpoint identifier")
    saved: bool = Field(..., description="Whether checkpoint was successfully saved")
    timestamp: datetime = Field(..., description="Checkpoint creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class SessionScoreResponse(BaseModel):
    """Session scoring response"""

    overall_score: float = Field(
        ..., ge=0.0, le=1.0, description="Overall session score"
    )
    phase_scores: dict[str, float] = Field(
        default_factory=dict, description="Individual phase scores"
    )
    completed_phases: int = Field(..., ge=0, description="Number of completed phases")
    total_phases: int = Field(..., ge=0, description="Total phases in session")

    class Config:
        use_enum_values = True


class TrainerFeedbackResponse(BaseModel):
    """Trainer feedback response"""

    phase: str = Field(..., description="Phase this feedback applies to")
    feedback_type: str = Field(
        ..., description="Type of feedback (positive/constructive/hint)"
    )
    message: str = Field(..., description="Feedback message")
    timestamp: datetime = Field(..., description="Feedback timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


class HintItemResponse(BaseModel):
    """Individual hint response"""

    hint_id: UUID = Field(..., description="Unique hint identifier")
    phase: str = Field(..., description="Phase this hint applies to")
    hint_text: str = Field(..., description="Hint content")
    difficulty: str = Field(..., description="Hint difficulty level")

    class Config:
        json_encoders = {UUID: str}


class NotesSubmissionResponse(BaseModel):
    """Medical notes submission response"""

    note_id: UUID = Field(..., description="Unique note identifier")
    saved: bool = Field(..., description="Whether note was successfully saved")
    validation_feedback: list[str] = Field(
        default_factory=list, description="Validation feedback on submitted notes"
    )

    class Config:
        json_encoders = {UUID: str}


class SessionSummaryResponse(BaseModel):
    """Condensed session info for list views"""

    id: UUID = Field(..., description="Session identifier")
    case_title: str = Field(..., description="Medical case title")
    specialty: str = Field(..., description="Medical specialty")
    phase: TrainingPhase = Field(..., description="Current phase")
    status: SessionStatus = Field(..., description="Session status")
    score: float | None = Field(None, description="Final or current score")
    duration_minutes: int | None = Field(
        None, description="Session duration in minutes"
    )
    completed_at: datetime | None = Field(None, description="Completion timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Student Progress Response Schema
class StudentProgressResponse(BaseModel):
    """Comprehensive student learning progress response"""

    student_id: UUID = Field(..., description="Student identifier")
    total_sessions: int = Field(
        ..., ge=0, description="Total number of training sessions"
    )
    completed_sessions: int = Field(
        ..., ge=0, description="Number of completed sessions"
    )
    completion_rate: float = Field(
        ..., ge=0.0, le=100.0, description="Session completion rate percentage"
    )
    average_score: float | None = Field(
        None, ge=0.0, le=1.0, description="Average performance score"
    )
    total_study_time_minutes: int = Field(
        ..., ge=0, description="Total study time in minutes"
    )
    specialty_progress: list[dict[str, Any]] = Field(
        default_factory=list, description="Progress breakdown by medical specialty"
    )
    recent_activity: list[dict[str, Any]] = Field(
        default_factory=list, description="Recent training session activity"
    )
    last_activity_at: datetime | None = Field(
        None, description="Timestamp of last training activity"
    )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Chat and Streaming Response Schemas
class ChatResponse(BaseModel):
    """AI agent response in training conversation"""

    agent_response: str = Field(..., description="Agent's response message")
    agent_type: AgentType = Field(..., description="Type of responding agent")
    phase: TrainingPhase = Field(..., description="Current training phase")
    timestamp: datetime = Field(..., description="Response timestamp")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Response metadata (confidence, hints, etc.)"
    )
    session_id: UUID = Field(..., description="Associated session identifier")
    message_id: str | None = Field(None, description="Unique message identifier")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class StreamingChatResponse(BaseModel):
    """SSE streaming chat response chunk"""

    chunk: str = Field(..., description="Response text chunk")
    agent_type: AgentType = Field(..., description="Responding agent type")
    phase: TrainingPhase = Field(..., description="Current phase")
    is_complete: bool = Field(default=False, description="Whether response is complete")
    chunk_index: int = Field(..., ge=0, description="Chunk sequence number")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Streaming metadata"
    )

    class Config:
        use_enum_values = True


class PhaseTransitionResponse(BaseModel):
    """Response for phase transition events"""

    from_phase: TrainingPhase = Field(..., description="Previous training phase")
    to_phase: TrainingPhase = Field(..., description="New training phase")
    transition_reason: str = Field(..., description="Reason for phase change")
    phase_score: float | None = Field(None, description="Score for completed phase")
    feedback: str | None = Field(None, description="Trainer feedback on transition")
    timestamp: datetime = Field(..., description="Transition timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}


# Medical Content Response Schemas
class SpecialtyResponse(BaseModel):
    """Medical specialty information response"""

    id: UUID = Field(..., description="Specialty identifier")
    name: str = Field(..., description="Specialty name")
    description: str = Field(..., description="Specialty description")
    difficulty_level: str = Field(..., description="Recommended skill level")
    case_count: int = Field(..., ge=0, description="Available cases in this specialty")
    average_session_duration: int | None = Field(
        None, description="Average session duration in minutes"
    )
    is_active: bool = Field(True, description="Whether the specialty is active")

    class Config:
        json_encoders = {UUID: str}


class CaseResponse(BaseModel):
    """Medical case information response"""

    id: UUID = Field(..., description="Case identifier")
    title: str = Field(..., description="Case title")
    description: str = Field(..., description="Case description")
    specialty_id: UUID = Field(..., description="Associated specialty identifier")
    specialty_name: str = Field(..., description="Medical specialty name")
    difficulty_level: str = Field(..., description="Case difficulty level")
    estimated_duration_minutes: int = Field(
        ..., ge=1, description="Estimated completion time in minutes"
    )
    learning_objectives: list[str] = Field(
        ..., description="Key learning objectives for this case"
    )
    patient_demographics: dict[str, Any] = Field(
        default_factory=dict, description="Patient demographic information"
    )
    chief_complaint: str = Field(..., description="Patient's main concern")
    is_completed: bool = Field(..., description="Student completion status")
    completion_rate: float = Field(
        ..., ge=0.0, le=100.0, description="Overall completion rate percentage"
    )
    # Add explicit completion_status for tests that reference this field
    completion_status: str | None = Field(
        default=None, description="Student completion status (completed/not_completed)"
    )
    created_at: datetime = Field(..., description="Case creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class CaseScenarioResponse(BaseModel):
    """Patient scenario response for specific training phase"""

    phase: str = Field(..., description="Training phase identifier")
    scenario_text: str = Field(..., description="Scenario description for this phase")
    expected_responses: list[str] = Field(
        ..., description="Expected student responses or actions"
    )
    hints: list[str] = Field(
        default_factory=list, description="Available hints for this phase"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional phase-specific metadata"
    )


class RecommendedCaseResponse(BaseModel):
    """AI-recommended case response with reasoning"""

    id: UUID = Field(..., description="Case identifier")
    title: str = Field(..., description="Case title")
    specialty_name: str = Field(..., description="Medical specialty name")
    difficulty_level: str = Field(..., description="Case difficulty level")
    recommendation_reason: str = Field(
        ..., description="AI reasoning for why this case is recommended"
    )
    confidence_score: float = Field(
        ..., ge=0.0, le=1.0, description="AI confidence in recommendation (0.0-1.0)"
    )
    estimated_duration_minutes: int = Field(
        ..., ge=1, description="Estimated completion time"
    )
    learning_objectives: list[str] = Field(..., description="Key learning objectives")

    class Config:
        json_encoders = {UUID: str}


class ReportResponse(BaseModel):
    """Performance report response"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated session identifier")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(
        ..., ge=0.0, le=1.0, description="Overall performance score"
    )
    phase_scores: dict[str, float] = Field(..., description="Individual phase scores")
    strengths: list[str] = Field(..., description="Identified student strengths")
    areas_for_improvement: list[str] = Field(
        ..., description="Areas needing improvement"
    )
    recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(
        default_factory=dict, description="Detailed phase-by-phase feedback"
    )
    generated_at: datetime = Field(..., description="Report generation timestamp")
    report_type: str = Field(..., description="Type of report generated")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Pagination and List Response Schemas
class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response wrapper for list endpoints"""

    items: list[T] = Field(..., description="List of items for current page")
    total: int = Field(..., ge=0, description="Total number of items")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=1, description="Total number of pages")
    has_next: bool = Field(..., description="Whether next page exists")
    has_previous: bool = Field(..., description="Whether previous page exists")

    class Config:
        # Enable generic types in OpenAPI
        arbitrary_types_allowed = True


# Specialized paginated responses for common use cases
class PaginatedSessionsResponse(BaseModel):
    """Paginated training sessions response"""

    items: list[SessionSummaryResponse] = Field(..., description="Session summaries")
    total: int = Field(..., ge=0, description="Total number of sessions")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=1, description="Total number of pages")
    has_next: bool = Field(..., description="Whether next page exists")
    has_previous: bool = Field(..., description="Whether previous page exists")


class PaginatedCasesResponse(BaseModel):
    """Paginated medical cases response"""

    items: list[CaseResponse] = Field(..., description="Medical cases")
    total: int = Field(..., ge=0, description="Total number of cases")
    page: int = Field(..., ge=1, description="Current page number")
    limit: int = Field(..., ge=1, description="Items per page")
    total_pages: int = Field(..., ge=1, description="Total number of pages")
    has_next: bool = Field(..., description="Whether next page exists")
    has_previous: bool = Field(..., description="Whether previous page exists")


# Error Response Schemas
class ErrorDetail(BaseModel):
    """Detailed error information"""

    code: str = Field(..., description="Error code identifier")
    message: str = Field(..., description="Human-readable error message")
    field: str | None = Field(None, description="Field causing validation error")
    context: dict[str, Any] = Field(
        default_factory=dict, description="Additional error context"
    )


class ErrorResponse(BaseModel):
    """Standard error response format"""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error description")
    details: list[ErrorDetail] | None = Field(
        None, description="Detailed error information"
    )
    timestamp: datetime = Field(..., description="Error timestamp")
    request_id: str | None = Field(None, description="Request tracking identifier")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# Health Check Response
class HealthResponse(BaseModel):
    """API health status response"""

    status: str = Field(..., description="Health status (healthy/unhealthy)")
    timestamp: datetime = Field(..., description="Health check timestamp")
    version: str = Field(..., description="API version")
    database: str = Field(..., description="Database connection status")
    agents: str = Field(..., description="AI agents status")
    dependencies: dict[str, str] = Field(
        default_factory=dict, description="External dependency statuses"
    )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()}


# Hint and Help Response Schemas
class HintResponse(BaseModel):
    """Training hint response from trainer agent"""

    hint: str = Field(..., description="Hint or guidance text")
    phase: TrainingPhase = Field(..., description="Phase this hint applies to")
    difficulty_level: str = Field(..., description="Hint difficulty level")
    hint_type: str = Field(
        ..., description="Type of hint (diagnostic/procedural/knowledge)"
    )
    timestamp: datetime = Field(..., description="Hint generation timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}


# Session Completion Response Schema (T058)
class SessionCompletionResponse(BaseModel):
    """Response for session completion endpoint with comprehensive assessment"""

    session_id: UUID = Field(..., description="Unique session identifier")
    completion_status: str = Field(..., description="Completion status (completed/failed)")
    final_score: float = Field(
        ..., ge=0.0, le=100.0, description="Final session score (0-100)"
    )
    performance_report: dict[str, Any] = Field(
        ..., description="Detailed performance report including all metrics"
    )
    badges_earned: list[dict[str, Any]] = Field(
        default_factory=list, description="List of badges/achievements earned"
    )
    completion_timestamp: datetime = Field(
        ..., description="Session completion timestamp"
    )
    next_recommended_cases: list[dict[str, Any]] = Field(
        default_factory=list, description="AI-recommended next cases based on performance"
    )
    medical_compliance: dict[str, Any] = Field(
        default_factory=dict,
        description="Medical education compliance and standards validation"
    )

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


# Reports Response Schemas
class StudentReportsResponse(BaseModel):
    """Response for student performance reports list"""

    reports: list[dict[str, Any]] = Field(..., description="List of performance reports")
    total_count: int = Field(..., description="Total number of reports")
    student_id: UUID = Field(..., description="Student identifier")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Reports per page")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ReportResponse(BaseModel):
    """Response for individual performance report"""

    id: UUID = Field(..., description="Report identifier")
    session_id: UUID = Field(..., description="Associated training session")
    student_id: UUID = Field(..., description="Student identifier")
    overall_score: float = Field(..., description="Overall performance score")
    diagnostic_accuracy: float = Field(..., description="Diagnostic accuracy score")
    communication_score: float = Field(..., description="Communication quality score")
    time_efficiency: float = Field(..., description="Time management score")
    areas_of_strength: list[str] = Field(..., description="Identified strengths")
    improvement_areas: list[str] = Field(..., description="Areas for improvement")
    learning_recommendations: list[str] = Field(..., description="Learning recommendations")
    detailed_feedback: dict[str, Any] = Field(..., description="Detailed performance feedback")
    generated_at: datetime = Field(..., description="Report generation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class LearningAnalyticsResponse(BaseModel):
    """Response for comprehensive learning analytics"""

    student_performance_summary: dict[str, Any] = Field(..., description="Overall performance summary")
    specialty_performance: dict[str, Any] = Field(..., description="Performance by medical specialty")
    competency_progression: dict[str, float] = Field(..., description="Core competency progression")
    learning_recommendations: list[dict[str, Any]] = Field(..., description="Personalized recommendations")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class ShareReportResponse(BaseModel):
    """Response for report sharing operation"""

    share_id: UUID = Field(..., description="Share identifier")
    report_id: UUID = Field(..., description="Shared report identifier")
    shared_with: str = Field(..., description="Recipient email address")
    share_link: str = Field(..., description="Secure sharing link")
    expires_at: datetime = Field(..., description="Share expiration timestamp")
    created_at: datetime = Field(..., description="Share creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}
