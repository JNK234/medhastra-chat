# ABOUTME: Core data models module for medical training system
# ABOUTME: Exports all entity models for application use

from .medical_case import (
    MedicalCase,
    MedicalCaseCreate,
    MedicalCaseResponse,
    MedicalCaseSummary,
    MedicalCaseUpdate,
)
from .medical_specialty import (
    MedicalSpecialty,
    MedicalSpecialtyCreate,
    MedicalSpecialtyResponse,
    MedicalSpecialtyUpdate,
    SpecialtySummary,
)
from .patient_scenario import (
    PatientBehavior,
    PatientScenario,
    PatientScenarioCreate,
    PatientScenarioResponse,
    PatientScenarioUpdate,
)
from .performance_report import (
    PerformanceReport,
    PerformanceReportCreate,
    PerformanceReportResponse,
    PerformanceSummary,
)
from .student import Student, StudentCreate, StudentResponse, StudentUpdate
from .trainer_feedback import (
    FeedbackSummary,
    TrainerFeedback,
    TrainerFeedbackCreate,
    TrainerFeedbackResponse,
)
from .training_session import (
    SessionProgress,
    TrainingSession,
    TrainingSessionCreate,
    TrainingSessionResponse,
    TrainingSessionUpdate,
)

__all__ = [
    # Core entities
    "Student",
    "MedicalCase",
    "TrainingSession",
    "MedicalSpecialty",
    "PerformanceReport",
    "PatientScenario",
    "TrainerFeedback",
    # Create models
    "StudentCreate",
    "MedicalCaseCreate",
    "TrainingSessionCreate",
    "MedicalSpecialtyCreate",
    "PerformanceReportCreate",
    "PatientScenarioCreate",
    "TrainerFeedbackCreate",
    # Update models
    "StudentUpdate",
    "MedicalCaseUpdate",
    "TrainingSessionUpdate",
    "MedicalSpecialtyUpdate",
    "PatientScenarioUpdate",
    # Response models
    "StudentResponse",
    "MedicalCaseResponse",
    "TrainingSessionResponse",
    "MedicalSpecialtyResponse",
    "PerformanceReportResponse",
    "PatientScenarioResponse",
    "TrainerFeedbackResponse",
    # Summary and utility models
    "MedicalCaseSummary",
    "SpecialtySummary",
    "PerformanceSummary",
    "SessionProgress",
    "FeedbackSummary",
    "PatientBehavior",
]
