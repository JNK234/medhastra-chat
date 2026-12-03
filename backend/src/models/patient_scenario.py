# ABOUTME: PatientScenario entity model for AI agent behavior simulation
# ABOUTME: Defines simulated patient information and response patterns for training

from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class PatientScenario(BaseModel):
    """Simulated patient information for AI agent behavior"""

    id: UUID = Field(default_factory=uuid4, description="Unique scenario identifier")
    case_id: UUID = Field(..., description="Associated medical case")
    patient_persona: dict[str, Any] = Field(
        ..., description="Personality and communication style"
    )
    symptom_progression: dict[str, Any] = Field(
        ..., description="How symptoms develop over time"
    )
    response_patterns: dict[str, Any] = Field(
        ..., description="How patient responds to questions"
    )
    pain_descriptions: dict[str, Any] = Field(
        ..., description="How patient describes discomfort"
    )
    emotional_state: dict[str, Any] = Field(
        ..., description="Anxiety and cooperation level"
    )
    background_story: str = Field(
        ..., min_length=50, description="Patient's personal context"
    )

    @validator("patient_persona")
    def validate_patient_persona(cls, v):
        """Validate patient persona contains required fields"""
        required_fields = ["age", "gender", "communication_style", "personality_traits"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Patient persona must include {field}")

        if not isinstance(v.get("age"), int) or v.get("age") < 0:
            raise ValueError("Age must be a non-negative integer")

        return v

    @validator("symptom_progression")
    def validate_symptom_progression(cls, v):
        """Validate symptom progression has consistent timeline"""
        if "timeline" not in v:
            raise ValueError("Symptom progression must include timeline")

        timeline = v["timeline"]
        if not isinstance(timeline, list) or len(timeline) == 0:
            raise ValueError("Timeline must be a non-empty list")

        for event in timeline:
            if (
                not isinstance(event, dict)
                or "time" not in event
                or "symptoms" not in event
            ):
                raise ValueError("Each timeline event must have time and symptoms")

        return v

    @validator("response_patterns")
    def validate_response_patterns(cls, v):
        """Validate response patterns align with medical condition"""
        required_patterns = [
            "direct_questions",
            "open_ended",
            "pain_scale",
            "cooperation_level",
        ]
        for pattern in required_patterns:
            if pattern not in v:
                raise ValueError(f"Response patterns must include {pattern}")

        cooperation = v.get("cooperation_level")
        if cooperation not in ["low", "medium", "high"]:
            raise ValueError("Cooperation level must be low, medium, or high")

        return v

    @validator("background_story")
    def validate_background_story(cls, v):
        """Validate background story provides adequate context"""
        if not v or len(v.strip()) < 50:
            raise ValueError("Background story must be at least 50 characters")
        return v.strip()

    def get_symptom_at_time(self, time_point: str) -> list[str]:
        """Get symptoms present at a specific time point"""
        symptoms = []
        timeline = self.symptom_progression.get("timeline", [])

        for event in timeline:
            if event.get("time") == time_point:
                symptoms.extend(event.get("symptoms", []))

        return symptoms

    def get_response_style(self, question_type: str) -> dict[str, Any]:
        """Get appropriate response style for question type"""
        return self.response_patterns.get(
            question_type, self.response_patterns.get("direct_questions", {})
        )

    class Config:
        json_encoders = {UUID: str}


class PatientScenarioCreate(BaseModel):
    """Patient scenario creation request model"""

    case_id: UUID = Field(..., description="Associated medical case")
    patient_persona: dict[str, Any] = Field(
        ..., description="Patient personality and style"
    )
    symptom_progression: dict[str, Any] = Field(
        ..., description="Symptom development timeline"
    )
    response_patterns: dict[str, Any] = Field(
        ..., description="Response behavior patterns"
    )
    pain_descriptions: dict[str, Any] = Field(
        ..., description="Pain communication patterns"
    )
    emotional_state: dict[str, Any] = Field(
        ..., description="Emotional and cooperation state"
    )
    background_story: str = Field(
        ..., min_length=50, description="Patient background context"
    )


class PatientScenarioUpdate(BaseModel):
    """Patient scenario update request model"""

    patient_persona: dict[str, Any] | None = Field(
        None, description="Updated patient persona"
    )
    symptom_progression: dict[str, Any] | None = Field(
        None, description="Updated symptom progression"
    )
    response_patterns: dict[str, Any] | None = Field(
        None, description="Updated response patterns"
    )
    pain_descriptions: dict[str, Any] | None = Field(
        None, description="Updated pain descriptions"
    )
    emotional_state: dict[str, Any] | None = Field(
        None, description="Updated emotional state"
    )
    background_story: str | None = Field(
        None, min_length=50, description="Updated background story"
    )


class PatientScenarioResponse(BaseModel):
    """Patient scenario response model for API endpoints"""

    id: UUID = Field(..., description="Scenario identifier")
    case_id: UUID = Field(..., description="Associated medical case")
    patient_persona: dict[str, Any] = Field(
        ..., description="Patient personality traits"
    )
    background_story: str = Field(..., description="Patient background context")

    class Config:
        json_encoders = {UUID: str}


class PatientBehavior(BaseModel):
    """Real-time patient behavior configuration for AI agents"""

    scenario_id: UUID = Field(..., description="Associated scenario")
    current_emotional_state: str = Field(..., description="Current emotional state")
    pain_level: int = Field(..., ge=0, le=10, description="Current pain level (0-10)")
    cooperation_level: str = Field(..., description="Current cooperation level")
    fatigue_level: str = Field(default="normal", description="Patient fatigue level")
    anxiety_level: str = Field(default="normal", description="Patient anxiety level")

    class Config:
        json_encoders = {UUID: str}
