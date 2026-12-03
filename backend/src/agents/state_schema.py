# ABOUTME: Graph state schema for medical training session using LangGraph TypedDict
# ABOUTME: Defines the shared state between Patient, Student, and Trainer agents

from datetime import datetime

# Training phases as per requirements
from enum import Enum
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class TrainingPhase(str, Enum):
    """Sequential phases in medical training workflow - matches database model"""

    HISTORY = "history"
    REVIEW_SYSTEMS = "review_systems"
    PHYSICAL_EXAM = "physical_exam"
    DIFFERENTIAL = "differential"
    LAB_ORDERS = "lab_orders"
    ASSESSMENT = "assessment"
    TREATMENT = "treatment"


# Keep the literal type for backward compatibility if needed
TrainingPhaseLiteral = Literal[
    "history_collection",
    "review_of_systems",
    "physical_examination",
    "differential_diagnosis",
    "lab_work_imaging",
    "assessment",
    "treatment_planning",
]

# Use LangChain's BaseMessage for better compatibility
# Custom metadata will be stored in additional_kwargs


class PhaseProgress(TypedDict):
    """Progress tracking for each training phase"""

    phase: TrainingPhase
    started_at: datetime | None
    completed_at: datetime | None
    score: float | None  # 0.0 to 1.0
    feedback_given: bool
    key_points_covered: list[str]
    missed_points: list[str]


class MedicalCaseData(TypedDict):
    """Patient case scenario data"""

    case_id: str
    specialty: str  # Internal Medicine, Cardiology, etc.
    patient_name: str
    age: int
    gender: str
    chief_complaint: str
    history_of_present_illness: str
    past_medical_history: list[str]
    medications: list[str]
    allergies: list[str]
    social_history: dict[str, str]
    family_history: list[str]
    review_of_systems: dict[str, str]
    physical_exam_findings: dict[str, str]
    lab_results: dict[str, Any]
    imaging_results: dict[str, str]
    correct_diagnoses: list[str]
    differential_diagnoses: list[str]
    treatment_plan: list[str]


class GraphState(TypedDict):
    """Main state schema for LangGraph workflow - extends MessagesState pattern"""

    # Core messages using LangGraph's add_messages pattern
    messages: Annotated[list[BaseMessage], add_messages]

    # Session identification
    session_id: str
    student_id: str

    # Phase management
    current_phase: TrainingPhase
    phase_progress: dict[TrainingPhase, PhaseProgress]
    phases_completed: list[TrainingPhase]

    # Medical case context
    case_data: MedicalCaseData

    # Performance tracking
    overall_score: float  # Cumulative score across phases
    student_responses: dict[TrainingPhase, list[str]]  # Track what student said

    # Agent control flags
    trainer_should_intervene: bool  # Signal for trainer to provide feedback
    phase_transition_pending: bool  # Waiting for phase change approval
    session_complete: bool

    # Error handling
    error: str | None
    retry_count: int

    # Additional metadata
    created_at: datetime
    updated_at: datetime
    session_metadata: dict[str, Any]  # For custom flags, settings, etc.
