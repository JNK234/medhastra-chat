# ABOUTME: Student entity model for medical training system
# ABOUTME: Represents medical trainees and their learning profiles

from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field, validator


class LevelEnum(str, Enum):
    """Student proficiency levels"""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Student(BaseModel):
    """Medical trainee using the training system"""

    id: UUID = Field(default_factory=uuid4, description="Unique student identifier")
    email: EmailStr = Field(..., description="Student email for authentication")
    name: str = Field(
        ..., min_length=2, max_length=100, description="Student full name"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Account creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last profile update"
    )
    specialty_preferences: list[str] = Field(
        ..., min_items=1, description="Preferred medical specialties"
    )
    current_level: LevelEnum = Field(
        default=LevelEnum.BEGINNER, description="Current proficiency level"
    )

    @validator("name")
    def name_must_not_be_empty(cls, v):
        """Validate name is not empty or whitespace only"""
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

    @validator("specialty_preferences")
    def at_least_one_specialty(cls, v):
        """Validate at least one specialty preference is provided"""
        if not v or len(v) == 0:
            raise ValueError("At least one specialty preference is required")
        return v

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class StudentCreate(BaseModel):
    """Student creation request model"""

    email: EmailStr = Field(..., description="Student email for authentication")
    name: str = Field(
        ..., min_length=2, max_length=100, description="Student full name"
    )
    specialty_preferences: list[str] = Field(
        ..., min_items=1, description="Preferred medical specialties"
    )
    current_level: LevelEnum = Field(
        default=LevelEnum.BEGINNER, description="Starting proficiency level"
    )


class StudentUpdate(BaseModel):
    """Student update request model"""

    name: str | None = Field(
        None, min_length=2, max_length=100, description="Updated student name"
    )
    specialty_preferences: list[str] | None = Field(
        None, min_items=1, description="Updated specialty preferences"
    )
    current_level: LevelEnum | None = Field(
        None, description="Updated proficiency level"
    )


class StudentResponse(BaseModel):
    """Student response model for API endpoints"""

    id: UUID = Field(..., description="Student identifier")
    email: EmailStr = Field(..., description="Student email")
    name: str = Field(..., description="Student name")
    specialty_preferences: list[str] = Field(..., description="Preferred specialties")
    current_level: LevelEnum = Field(..., description="Current proficiency level")
    created_at: datetime = Field(..., description="Account creation timestamp")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}
