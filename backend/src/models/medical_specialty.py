# ABOUTME: MedicalSpecialty entity model for organizing medical training cases
# ABOUTME: Represents medical domain categories and case distribution tracking

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class MedicalSpecialty(BaseModel):
    """Medical domain categories for case organization"""

    id: UUID = Field(default_factory=uuid4, description="Unique specialty identifier")
    name: str = Field(..., min_length=2, max_length=100, description="Specialty name")
    description: str = Field(
        ..., min_length=10, max_length=500, description="Specialty overview"
    )
    case_count: int = Field(default=0, ge=0, description="Number of active cases")
    difficulty_distribution: dict[str, int] = Field(
        default_factory=dict, description="Case counts by difficulty level"
    )
    is_active: bool = Field(default=True, description="Specialty availability status")
    created_at: datetime = Field(
        default_factory=datetime.utcnow, description="Creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.utcnow, description="Last update timestamp"
    )

    @validator("name")
    def name_must_not_be_empty(cls, v):
        """Validate name is not empty or whitespace only"""
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

    @validator("description")
    def description_must_not_be_empty(cls, v):
        """Validate description is not empty or whitespace only"""
        if not v or not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()

    @validator("difficulty_distribution")
    def validate_difficulty_distribution(cls, v):
        """Validate difficulty distribution structure and values"""
        valid_levels = {"beginner", "intermediate", "advanced"}
        for level, count in v.items():
            if level not in valid_levels:
                raise ValueError(f"Invalid difficulty level: {level}")
            if count < 0:
                raise ValueError(f"Negative count not allowed for {level}")
        return v

    @validator("case_count")
    def case_count_must_be_non_negative(cls, v):
        """Validate case count is non-negative"""
        if v < 0:
            raise ValueError("Case count must be non-negative")
        return v

    def has_minimum_cases_for_selection(self) -> bool:
        """Check if specialty has minimum cases required for student selection"""
        return self.case_count >= 5

    def get_case_distribution_ratio(self) -> dict[str, float]:
        """Calculate percentage distribution of cases by difficulty"""
        if self.case_count == 0:
            return {"beginner": 0.0, "intermediate": 0.0, "advanced": 0.0}

        return {
            level: (count / self.case_count) * 100
            for level, count in self.difficulty_distribution.items()
        }

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class MedicalSpecialtyCreate(BaseModel):
    """Medical specialty creation request model"""

    name: str = Field(..., min_length=2, max_length=100, description="Specialty name")
    description: str = Field(
        ..., min_length=10, max_length=500, description="Specialty description"
    )
    is_active: bool = Field(default=True, description="Initial active status")


class MedicalSpecialtyUpdate(BaseModel):
    """Medical specialty update request model"""

    name: str | None = Field(
        None, min_length=2, max_length=100, description="Updated name"
    )
    description: str | None = Field(
        None, min_length=10, max_length=500, description="Updated description"
    )
    is_active: bool | None = Field(None, description="Updated active status")


class MedicalSpecialtyResponse(BaseModel):
    """Medical specialty response model for API endpoints"""

    id: UUID = Field(..., description="Specialty identifier")
    name: str = Field(..., description="Specialty name")
    description: str = Field(..., description="Specialty description")
    case_count: int = Field(..., description="Number of active cases")
    difficulty_distribution: dict[str, int] = Field(
        ..., description="Cases by difficulty"
    )
    is_active: bool = Field(..., description="Availability status")
    created_at: datetime = Field(..., description="Creation timestamp")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


class SpecialtySummary(BaseModel):
    """Simplified specialty model for listing and selection"""

    id: UUID = Field(..., description="Specialty identifier")
    name: str = Field(..., description="Specialty name")
    case_count: int = Field(..., description="Number of available cases")
    difficulty_distribution: dict[str, int] = Field(
        ..., description="Cases by difficulty"
    )

    class Config:
        json_encoders = {UUID: str}


class SpecialtyStats(BaseModel):
    """Statistical information about a medical specialty"""

    specialty_id: UUID = Field(..., description="Specialty identifier")
    total_cases: int = Field(..., description="Total case count")
    active_cases: int = Field(..., description="Active case count")
    case_distribution: dict[str, float] = Field(
        ..., description="Percentage distribution by difficulty"
    )
    average_completion_rate: float | None = Field(
        None, description="Average student completion rate"
    )
    popular_cases: list | None = Field(
        None, description="Most frequently selected cases"
    )

    class Config:
        json_encoders = {UUID: str}
