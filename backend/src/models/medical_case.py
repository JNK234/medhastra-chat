# ABOUTME: MedicalCase entity model for structured patient scenarios
# ABOUTME: Represents training cases with patient information and learning objectives

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class DifficultyLevel(str, Enum):
    """Case difficulty levels"""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class CaseStatus(str, Enum):
    """Medical case publication status"""

    DRAFT = "draft"
    REVIEW = "review"
    ACTIVE = "active"
    ARCHIVED = "archived"


class MedicalCase(BaseModel):
    """Structured patient scenario for training purposes"""

    id: UUID = Field(default_factory=uuid4, description="Unique case identifier")
    title: str = Field(
        ..., min_length=3, max_length=200, description="Case title/identifier"
    )
    specialty_id: UUID = Field(..., description="Associated medical specialty")
    difficulty_level: DifficultyLevel = Field(..., description="Case complexity level")
    patient_background: dict[str, Any] = Field(
        ..., description="Patient demographics and medical history"
    )
    presenting_symptoms: list[str] = Field(
        ..., min_items=1, description="Initial patient complaints"
    )
    expected_findings: dict[str, Any] = Field(
        ..., description="Physical exam and lab results by phase"
    )
    correct_diagnoses: list[str] = Field(
        ..., min_items=2, max_items=5, description="Expected differential diagnoses"
    )
    treatment_protocols: dict[str, Any] = Field(
        ..., description="Recommended treatment plans"
    )
    learning_objectives: list[str] = Field(
        ..., min_items=1, max_items=5, description="Educational goals"
    )
    case_content: dict[str, Any] = Field(
        ..., description="Detailed patient information for AI agents"
    )
    created_by: UUID = Field(..., description="Medical expert who authored case")
    version: int = Field(default=1, ge=1, description="Content version tracking")
    is_active: bool = Field(default=False, description="Published/draft status")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )

    @validator("title")
    def title_must_not_be_empty(cls, v):
        """Validate title is not empty or whitespace only"""
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        return v.strip()

    @validator("expected_findings")
    def must_have_sufficient_findings(cls, v):
        """Validate at least 3 expected findings are provided"""
        if not v or len(v) < 3:
            raise ValueError("Must have at least 3 expected findings")
        return v

    @validator("correct_diagnoses")
    def validate_diagnosis_count(cls, v):
        """Validate diagnosis count is within acceptable range"""
        if not v or len(v) < 2:
            raise ValueError("Must have at least 2 correct diagnoses")
        if len(v) > 5:
            raise ValueError("Cannot have more than 5 correct diagnoses")
        return v

    @validator("learning_objectives")
    def validate_objectives_count(cls, v):
        """Validate learning objectives count"""
        if not v or len(v) == 0:
            raise ValueError("At least one learning objective required")
        if len(v) > 5:
            raise ValueError("Cannot have more than 5 learning objectives")
        return v

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class MedicalCaseCreate(BaseModel):
    """Medical case creation request model"""

    title: str = Field(..., min_length=3, max_length=200, description="Case title")
    specialty_id: UUID = Field(..., description="Associated medical specialty")
    difficulty_level: DifficultyLevel = Field(..., description="Case complexity level")
    patient_background: dict[str, Any] = Field(
        ..., description="Patient demographics and history"
    )
    presenting_symptoms: list[str] = Field(
        ..., min_items=1, description="Initial symptoms"
    )
    expected_findings: dict[str, Any] = Field(
        ..., description="Expected findings by phase"
    )
    correct_diagnoses: list[str] = Field(
        ..., min_items=2, max_items=5, description="Correct diagnoses"
    )
    treatment_protocols: dict[str, Any] = Field(..., description="Treatment plans")
    learning_objectives: list[str] = Field(
        ..., min_items=1, max_items=5, description="Learning goals"
    )
    case_content: dict[str, Any] = Field(..., description="AI agent content")
    created_by: UUID = Field(..., description="Author ID")


class MedicalCaseUpdate(BaseModel):
    """Medical case update request model"""

    title: str | None = Field(
        None, min_length=3, max_length=200, description="Updated title"
    )
    difficulty_level: DifficultyLevel | None = Field(
        None, description="Updated difficulty"
    )
    patient_background: dict[str, Any] | None = Field(
        None, description="Updated patient background"
    )
    presenting_symptoms: list[str] | None = Field(
        None, min_items=1, description="Updated symptoms"
    )
    expected_findings: dict[str, Any] | None = Field(
        None, description="Updated findings"
    )
    correct_diagnoses: list[str] | None = Field(
        None, min_items=2, max_items=5, description="Updated diagnoses"
    )
    treatment_protocols: dict[str, Any] | None = Field(
        None, description="Updated treatments"
    )
    learning_objectives: list[str] | None = Field(
        None, min_items=1, max_items=5, description="Updated objectives"
    )
    case_content: dict[str, Any] | None = Field(None, description="Updated AI content")
    is_active: bool | None = Field(None, description="Publication status")


class MedicalCaseResponse(BaseModel):
    """Medical case response model for API endpoints"""

    id: UUID = Field(..., description="Case identifier")
    title: str = Field(..., description="Case title")
    specialty_id: UUID = Field(..., description="Associated specialty")
    difficulty_level: DifficultyLevel = Field(..., description="Difficulty level")
    presenting_symptoms: list[str] = Field(..., description="Initial symptoms")
    learning_objectives: list[str] = Field(..., description="Learning goals")
    is_active: bool = Field(..., description="Publication status")
    version: int = Field(..., description="Content version")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class MedicalCaseSummary(BaseModel):
    """Simplified case model for listing endpoints"""

    id: UUID = Field(..., description="Case identifier")
    title: str = Field(..., description="Case title")
    difficulty_level: DifficultyLevel = Field(..., description="Difficulty level")
    presenting_symptoms: list[str] = Field(..., description="Initial symptoms")

    class Config:
        use_enum_values = True
        json_encoders = {UUID: str}
