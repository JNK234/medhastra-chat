# ABOUTME: Request schemas for Medhastra medical training API endpoints
# ABOUTME: Defines Pydantic models for validating incoming API request data

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, validator

from ..agents.state_schema import TrainingPhase


class PasswordStrength(str, Enum):
    """Password complexity requirements"""

    WEAK = "weak"
    MEDIUM = "medium"
    STRONG = "strong"


# Authentication Request Schemas
class LoginRequest(BaseModel):
    """Student login request with email and password"""

    email: EmailStr = Field(..., description="Student email address")
    password: str = Field(..., min_length=8, description="Student password")

    @validator("password")
    def validate_password_strength(cls, v):
        """Basic password strength validation"""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class RegisterRequest(BaseModel):
    """New student registration request"""

    email: EmailStr = Field(..., description="Student email address")
    password: str = Field(..., min_length=8, description="Strong password")
    name: str = Field(
        ..., min_length=2, max_length=100, description="Student full name"
    )
    institution_name: str | None = Field(None, max_length=200, description="Institution name (e.g., 'Harvard Medical School')")
    specialty_preferences: list[str] = Field(
        default_factory=list, description="Initial medical specialty interests"
    )

    @validator("password")
    def validate_password_requirements(cls, v):
        """Validate password meets educational security standards"""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")

        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)

        if not (has_upper and has_lower and has_digit):
            raise ValueError(
                "Password must contain uppercase, lowercase, and numeric characters"
            )

        return v

    @validator("name")
    def validate_name_format(cls, v):
        """Ensure name is properly formatted"""
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()


class RefreshTokenRequest(BaseModel):
    """JWT refresh token request"""

    refresh_token: str = Field(..., description="Valid refresh token")


# Training Session Request Schemas
class CreateSessionRequest(BaseModel):
    """Create new medical training session"""

    case_id: UUID = Field(..., description="Medical case to practice")
    session_type: str = Field(
        default="practice", description="Type of training session"
    )
    config: dict[str, Any] = Field(
        default_factory=dict,
        description="Session configuration (time_limit_minutes, hints_enabled, etc.)",
    )


class UpdateSessionRequest(BaseModel):
    """Update existing training session state"""

    current_phase: str | None = Field(None, description="Updated training phase")
    phase_progress: dict[str, Any] | None = Field(
        None, description="Updated phase progress data"
    )
    session_metadata: dict[str, Any] | None = Field(
        None, description="Updated session metadata"
    )


class AdvancePhaseRequest(BaseModel):
    """Advance session to next phase with validation"""

    next_phase: str = Field(..., description="Target phase to advance to")
    validation_data: dict[str, Any] = Field(
        default_factory=dict, description="Data required for phase validation"
    )


class CreateCheckpointRequest(BaseModel):
    """Create session checkpoint"""

    checkpoint_name: str | None = Field(None, description="Optional checkpoint name")
    auto_save: bool = Field(default=True, description="Whether to auto-save checkpoint")


class SubmitNotesRequest(BaseModel):
    """Submit medical notes for assessment"""

    note_type: str = Field(
        ..., description="Type of medical note (assessment, progress, etc.)"
    )
    content: str = Field(..., min_length=1, description="Note content")
    phase: str | None = Field(None, description="Phase when note was created")
    structured_data: dict[str, Any] = Field(
        default_factory=dict, description="Structured medical data"
    )

    @validator("content")
    def validate_note_content(cls, v):
        """Validate medical note content"""
        if not v or not v.strip():
            raise ValueError("Note content cannot be empty")
        return v.strip()

    @validator("note_type")
    def validate_note_type(cls, v):
        """Validate note type"""
        valid_types = [
            "assessment",
            "progress",
            "treatment",
            "history",
            "physical_exam",
            "differential",
        ]
        if v not in valid_types:
            raise ValueError(f"Invalid note type. Must be one of: {valid_types}")
        return v


class ChatMessageRequest(BaseModel):
    """Student message to AI agents in training session"""

    message: str = Field(
        ..., min_length=1, max_length=2000, description="Student message content"
    )
    message_type: str = Field(default="text", description="Type of message content")
    metadata: dict[str, Any] | None = Field(
        default_factory=dict, description="Additional message metadata"
    )

    @validator("message")
    def validate_medical_content_safety(cls, v):
        """Basic medical content safety validation"""
        dangerous_keywords = [
            "suicide",
            "kill yourself",
            "harm yourself",
            "lethal dose",
            "overdose intentionally",
        ]

        message_lower = v.lower()
        for keyword in dangerous_keywords:
            if keyword in message_lower:
                raise ValueError(
                    f"Message contains potentially dangerous content: {keyword}"
                )

        return v.strip()

    @validator("message")
    def validate_message_length(cls, v):
        """Ensure message is within reasonable limits"""
        if len(v.strip()) < 1:
            raise ValueError("Message cannot be empty")
        return v


# Assessment Request Schemas
class CompleteSessionRequest(BaseModel):
    """Complete training session and generate report"""

    session_id: UUID = Field(..., description="Training session identifier")
    final_notes: str | None = Field(
        None, max_length=1000, description="Student's final clinical notes"
    )
    self_assessment: dict[str, Any] | None = Field(
        default_factory=dict, description="Student's self-evaluation"
    )


class GenerateReportRequest(BaseModel):
    """Generate performance report for completed session"""

    session_id: UUID = Field(..., description="Completed training session")
    report_type: str = Field(
        default="standard",
        description="Type of report to generate (standard/detailed/summary)",
    )
    include_recommendations: bool = Field(
        default=True, description="Include learning recommendations in report"
    )
    share_with_instructor: bool = Field(
        default=False, description="Make report accessible to instructors"
    )


# Medical Notes Request Schema
class MedicalNotesRequest(BaseModel):
    """Submit medical notes during assessment phase"""

    chief_complaint: str | None = Field(None, description="Patient's main concern")
    history_present_illness: str | None = Field(None, description="HPI documentation")
    physical_exam: str | None = Field(None, description="Physical examination findings")
    assessment: str | None = Field(None, description="Clinical assessment")
    plan: str | None = Field(None, description="Treatment plan")
    differential_diagnosis: list[str] | None = Field(
        default_factory=list, description="Differential diagnoses considered"
    )

    @validator("assessment")
    def validate_clinical_assessment(cls, v):
        """Validate clinical assessment for educational safety"""
        if v and len(v.strip()) > 0:
            # Basic validation - no dangerous recommendations
            dangerous_phrases = [
                "do not seek medical attention",
                "ignore symptoms",
                "self-medicate with",
                "stop all medications",
            ]

            assessment_lower = v.lower()
            for phrase in dangerous_phrases:
                if phrase in assessment_lower:
                    raise ValueError(
                        f"Assessment contains potentially dangerous advice: {phrase}"
                    )

        return v


# Hint Request Schema
class HintRequest(BaseModel):
    """Request hints from trainer agent"""

    phase: TrainingPhase = Field(..., description="Current training phase")
    specific_area: str | None = Field(
        None, description="Specific area where student needs help"
    )
    difficulty_level: str = Field(
        default="medium", description="Preferred hint difficulty level"
    )


# Pagination Request Schema
class PaginationRequest(BaseModel):
    """Pagination parameters for list endpoints"""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")
    sort_by: str | None = Field(None, description="Sort field")
    sort_order: str = Field(
        default="asc", pattern="^(asc|desc)$", description="Sort direction"
    )


# Search and Filter Request Schemas
class CaseSearchRequest(PaginationRequest):
    """Search and filter medical cases"""

    specialty: str | None = Field(None, description="Filter by medical specialty")
    difficulty: str | None = Field(None, description="Filter by difficulty level")
    keywords: str | None = Field(None, description="Search keywords in case content")
    completed_only: bool = Field(default=False, description="Only show completed cases")


class SessionHistoryRequest(PaginationRequest):
    """Filter student's session history"""

    specialty: str | None = Field(None, description="Filter by specialty")
    date_from: datetime | None = Field(None, description="Sessions from this date")
    date_to: datetime | None = Field(None, description="Sessions until this date")
    completed_only: bool = Field(default=False, description="Only completed sessions")


class ShareReportRequest(BaseModel):
    """Request to share performance report with external recipient"""

    recipient_email: str = Field(..., description="Email address of report recipient")
    recipient_role: str = Field(..., description="Role of recipient (instructor, supervisor, etc.)")
    share_permissions: list[str] = Field(..., description="List of permissions for shared report")
    expiry_days: int = Field(default=30, ge=1, le=365, description="Number of days until share expires")
    message: str | None = Field(None, max_length=500, description="Optional message to recipient")
