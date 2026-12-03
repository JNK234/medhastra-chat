# ABOUTME: Error schemas for Medhastra medical training API with safety-first design
# ABOUTME: Defines specialized Pydantic error models for medical training system failures and safety violations

from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from ..agents.state_schema import TrainingPhase


class ErrorSeverity(str, Enum):
    """Error severity levels for medical training context"""

    CRITICAL = "critical"  # Immediate safety concern
    HIGH = "high"  # Major training disruption
    MEDIUM = "medium"  # Moderate impact on learning
    LOW = "low"  # Minor inconvenience


class ErrorCategory(str, Enum):
    """Categories of errors in medical training system"""

    MEDICAL_SAFETY = "medical_safety"
    PHASE_VALIDATION = "phase_validation"
    SESSION_STATE = "session_state"
    AGENT_PROCESSING = "agent_processing"
    ACCESS_CONTROL = "access_control"
    RATE_LIMITING = "rate_limiting"
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"


class BaseTrainingError(BaseModel):
    """Base error schema for all medical training system errors"""

    error_code: str = Field(..., description="Unique error code identifier")
    error_category: ErrorCategory = Field(
        ..., description="Error category classification"
    )
    severity: ErrorSeverity = Field(..., description="Error severity level")
    message: str = Field(..., description="Human-readable error message")
    technical_message: str = Field(
        ..., description="Technical error details for developers"
    )
    user_message: str = Field(
        ..., description="Educational-appropriate message for students"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow, description="Error occurrence time"
    )
    correlation_id: str | None = Field(
        None, description="Request correlation ID for tracing"
    )
    context: dict[str, Any] = Field(
        default_factory=dict, description="Additional error context"
    )
    remediation_hints: list[str] = Field(
        default_factory=list, description="Student-friendly remediation suggestions"
    )

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat()}


class MedicalSafetyError(BaseTrainingError):
    """Error for dangerous medical content or safety violations"""

    error_category: Literal[ErrorCategory.MEDICAL_SAFETY] = Field(
        default=ErrorCategory.MEDICAL_SAFETY
    )
    severity: ErrorSeverity = Field(
        default=ErrorSeverity.CRITICAL, description="Always critical for safety"
    )

    safety_violation_type: str = Field(
        ..., description="Type of safety violation detected"
    )
    flagged_content: str | None = Field(
        None, description="Content that triggered safety check"
    )
    review_required: bool = Field(
        default=True, description="Whether manual review is required"
    )
    session_id: UUID | None = Field(
        None, description="Session where violation occurred"
    )
    student_id: UUID | None = Field(None, description="Student involved in violation")

    def __init__(self, **data):
        # Set default messages for medical safety
        if "user_message" not in data:
            data[
                "user_message"
            ] = "This content has been flagged for medical safety review. Please consult with your instructor."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Review medical ethics and safety guidelines",
                "Consult with clinical supervisor for guidance",
                "Focus on evidence-based medical practices",
            ]
        super().__init__(**data)


class PhaseValidationError(BaseTrainingError):
    """Error for invalid phase transitions or phase-specific validation failures"""

    error_category: Literal[ErrorCategory.PHASE_VALIDATION] = Field(
        default=ErrorCategory.PHASE_VALIDATION
    )

    current_phase: TrainingPhase = Field(..., description="Current training phase")
    attempted_phase: TrainingPhase | None = Field(
        None, description="Phase attempted to transition to"
    )
    missing_requirements: list[str] = Field(
        default_factory=list, description="Requirements not met for transition"
    )
    phase_score: float | None = Field(
        None, ge=0.0, le=1.0, description="Current phase score"
    )
    session_id: UUID = Field(..., description="Training session identifier")

    def __init__(self, **data):
        if "user_message" not in data:
            phase = data.get("current_phase", "current phase")
            data[
                "user_message"
            ] = f"Please complete all requirements in the {phase.replace('_', ' ')} phase before proceeding."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Review the learning objectives for this phase",
                "Ensure all clinical reasoning steps are documented",
                "Ask for hints if you're unsure about requirements",
            ]
        super().__init__(**data)


class SessionStateError(BaseTrainingError):
    """Error for session state conflicts or invalid session operations"""

    error_category: Literal[ErrorCategory.SESSION_STATE] = Field(
        default=ErrorCategory.SESSION_STATE
    )

    session_id: UUID = Field(..., description="Affected training session")
    current_state: str = Field(..., description="Current session state")
    attempted_operation: str = Field(..., description="Operation that failed")
    state_conflicts: list[str] = Field(
        default_factory=list, description="Specific state conflicts detected"
    )
    concurrent_operations: bool = Field(
        default=False, description="Whether concurrent operations detected"
    )
    last_valid_checkpoint: datetime | None = Field(
        None, description="Last valid session state timestamp"
    )

    def __init__(self, **data):
        if "user_message" not in data:
            data[
                "user_message"
            ] = "Your session encountered a state conflict. Your progress has been preserved."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Refresh your session to synchronize state",
                "Continue from your last saved progress",
                "Contact support if the issue persists",
            ]
        super().__init__(**data)


class AgentProcessingError(BaseTrainingError):
    """Error for LangGraph agent failures and AI processing issues"""

    error_category: Literal[ErrorCategory.AGENT_PROCESSING] = Field(
        default=ErrorCategory.AGENT_PROCESSING
    )

    agent_type: str = Field(
        ..., description="Type of agent that failed (patient/trainer/student)"
    )
    processing_step: str = Field(
        ..., description="Processing step where failure occurred"
    )
    langgraph_error: str | None = Field(
        None, description="LangGraph specific error message"
    )
    retry_count: int = Field(default=0, ge=0, description="Number of retries attempted")
    max_retries: int = Field(default=3, ge=1, description="Maximum retry attempts")
    fallback_available: bool = Field(
        default=False, description="Whether fallback processing is available"
    )
    session_id: UUID | None = Field(
        None, description="Session affected by processing error"
    )

    def __init__(self, **data):
        if "user_message" not in data:
            data[
                "user_message"
            ] = "The AI training system is experiencing technical difficulties. Please try again shortly."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Wait a moment and try your request again",
                "Simplify your question or input",
                "Contact technical support if the issue continues",
            ]
        super().__init__(**data)


class RateLimitError(BaseTrainingError):
    """Error for rate limiting violations"""

    error_category: Literal[ErrorCategory.RATE_LIMITING] = Field(
        default=ErrorCategory.RATE_LIMITING
    )
    severity: ErrorSeverity = Field(default=ErrorSeverity.MEDIUM)

    limit_type: str = Field(
        ..., description="Type of rate limit exceeded (requests/tokens/sessions)"
    )
    current_usage: int = Field(..., ge=0, description="Current usage count")
    limit_threshold: int = Field(..., ge=1, description="Rate limit threshold")
    reset_time: datetime = Field(..., description="When the rate limit resets")
    student_id: UUID | None = Field(None, description="Student who exceeded limits")
    institution_id: UUID | None = Field(
        None, description="Institution affected by limits"
    )

    def __init__(self, **data):
        if "user_message" not in data:
            reset_time = data.get("reset_time", "shortly")
            data[
                "user_message"
            ] = f"You've reached your usage limit. Access will be restored at {reset_time}."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Take a break and review your recent training sessions",
                "Focus on quality over quantity in your responses",
                "Consult with your instructor about optimal learning pace",
            ]
        super().__init__(**data)


class InstitutionAccessError(BaseTrainingError):
    """Error for institution-based access control violations"""

    error_category: Literal[ErrorCategory.ACCESS_CONTROL] = Field(
        default=ErrorCategory.ACCESS_CONTROL
    )
    severity: ErrorSeverity = Field(default=ErrorSeverity.HIGH)

    institution_id: UUID | None = Field(None, description="Institution identifier")
    resource_type: str = Field(..., description="Type of resource being accessed")
    required_permissions: list[str] = Field(
        default_factory=list, description="Permissions required for access"
    )
    student_permissions: list[str] = Field(
        default_factory=list, description="Student's current permissions"
    )
    access_level_required: str = Field(..., description="Minimum access level required")
    student_access_level: str = Field(..., description="Student's current access level")

    def __init__(self, **data):
        if "user_message" not in data:
            data[
                "user_message"
            ] = "You don't have permission to access this medical training resource."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Contact your institution administrator for access",
                "Ensure you're logged in with the correct account",
                "Check if your enrollment status is current",
            ]
        super().__init__(**data)


class ValidationError(BaseTrainingError):
    """Error for input validation failures with medical context"""

    error_category: Literal[ErrorCategory.VALIDATION] = Field(
        default=ErrorCategory.VALIDATION
    )
    severity: ErrorSeverity = Field(default=ErrorSeverity.LOW)

    field_errors: dict[str, list[str]] = Field(
        default_factory=dict, description="Field-specific validation errors"
    )
    invalid_fields: list[str] = Field(
        default_factory=list, description="List of fields with validation errors"
    )
    validation_rules: dict[str, str] = Field(
        default_factory=dict, description="Validation rules that failed"
    )
    medical_context: str | None = Field(
        None, description="Medical context for validation rules"
    )

    def __init__(self, **data):
        if "user_message" not in data:
            data[
                "user_message"
            ] = "Please correct the highlighted fields and try again."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Check that all required fields are completed",
                "Ensure medical terminology is spelled correctly",
                "Follow the format examples provided",
            ]
        super().__init__(**data)


class AuthenticationError(BaseTrainingError):
    """Error for authentication and authorization failures"""

    error_category: Literal[ErrorCategory.AUTHENTICATION] = Field(
        default=ErrorCategory.AUTHENTICATION
    )
    severity: ErrorSeverity = Field(default=ErrorSeverity.HIGH)

    auth_method: str = Field(..., description="Authentication method used")
    failure_reason: str = Field(
        ..., description="Specific reason for authentication failure"
    )
    lockout_time: datetime | None = Field(
        None, description="Account lockout expiration time"
    )
    login_attempts: int = Field(
        default=0, ge=0, description="Number of failed login attempts"
    )
    max_attempts: int = Field(
        default=5, ge=1, description="Maximum allowed login attempts"
    )

    def __init__(self, **data):
        if "user_message" not in data:
            data[
                "user_message"
            ] = "Authentication failed. Please check your credentials and try again."
        if "remediation_hints" not in data:
            data["remediation_hints"] = [
                "Verify your email and password are correct",
                "Check if your account is active",
                "Use the password reset option if needed",
            ]
        super().__init__(**data)


# Utility functions for error creation
def create_medical_safety_error(
    violation_type: str,
    flagged_content: str | None = None,
    session_id: UUID | None = None,
    student_id: UUID | None = None,
    correlation_id: str | None = None,
) -> MedicalSafetyError:
    """Factory function for creating medical safety errors"""
    return MedicalSafetyError(
        error_code=f"SAFETY_{violation_type.upper()}",
        safety_violation_type=violation_type,
        flagged_content=flagged_content,
        session_id=session_id,
        student_id=student_id,
        correlation_id=correlation_id,
        message=f"Medical safety violation detected: {violation_type}",
        technical_message=f"Safety check failed for violation type: {violation_type}",
    )


def create_phase_validation_error(
    current_phase: TrainingPhase,
    missing_requirements: list[str],
    session_id: UUID,
    attempted_phase: TrainingPhase | None = None,
    correlation_id: str | None = None,
) -> PhaseValidationError:
    """Factory function for creating phase validation errors"""
    return PhaseValidationError(
        error_code=f"PHASE_{current_phase.upper()}_VALIDATION",
        current_phase=current_phase,
        attempted_phase=attempted_phase,
        missing_requirements=missing_requirements,
        session_id=session_id,
        correlation_id=correlation_id,
        message=f"Phase validation failed for {current_phase}",
        technical_message=f"Requirements not met: {', '.join(missing_requirements)}",
    )


def create_agent_processing_error(
    agent_type: str,
    processing_step: str,
    langgraph_error: str | None = None,
    session_id: UUID | None = None,
    correlation_id: str | None = None,
) -> AgentProcessingError:
    """Factory function for creating agent processing errors"""
    return AgentProcessingError(
        error_code=f"AGENT_{agent_type.upper()}_PROCESSING",
        agent_type=agent_type,
        processing_step=processing_step,
        langgraph_error=langgraph_error,
        session_id=session_id,
        correlation_id=correlation_id,
        message=f"Agent processing failed: {agent_type} at {processing_step}",
        technical_message=langgraph_error
        or f"Processing failed at step: {processing_step}",
        severity=ErrorSeverity.MEDIUM,
    )


# Error response wrapper for FastAPI integration
class TrainingErrorResponse(BaseModel):
    """Wrapper for training error responses in FastAPI"""

    success: Literal[False] = Field(default=False)
    error: MedicalSafetyError | PhaseValidationError | SessionStateError | AgentProcessingError | RateLimitError | InstitutionAccessError | ValidationError | AuthenticationError = Field(
        ..., description="Specific error details"
    )
    status_code: int = Field(..., description="HTTP status code")

    class Config:
        use_enum_values = True
        json_encoders = {datetime: lambda v: v.isoformat(), UUID: str}


def create_access_control_error(
    error_code: str,
    message: str,
    resource_type: str = "resource",
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> InstitutionAccessError:
    """Factory function for creating access control errors"""
    return InstitutionAccessError(
        error_code=error_code,
        message=message,
        technical_message=f"Access denied for {resource_type}",
        user_message="You don't have permission to access this resource",
        resource_type=resource_type,
        correlation_id=correlation_id,
        context=context or {},
        required_permissions=[],
        student_permissions=[],
        access_level_required="student",
        student_access_level="unknown",
    )


def create_database_error(
    error_code: str,
    message: str,
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> BaseTrainingError:
    """Factory function for creating database errors"""
    return BaseTrainingError(
        error_code=error_code,
        message=message,
        technical_message="Database operation failed",
        user_message="A database error occurred. Please try again.",
        correlation_id=correlation_id,
        context=context or {},
    )


def create_authentication_error(
    error_code: str,
    message: str,
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> AuthenticationError:
    """Factory function for creating authentication errors"""
    return AuthenticationError(
        error_code=error_code,
        message=message,
        technical_message="Authentication failed",
        user_message="Authentication is required to access this resource",
        correlation_id=correlation_id,
        context=context or {},
        auth_method="jwt",
        failure_reason=message,
    )


def create_validation_error(
    error_code: str,
    message: str,
    field_errors: dict[str, str] | None = None,
    correlation_id: str | None = None,
) -> ValidationError:
    """Factory function for creating validation errors"""
    return ValidationError(
        error_code=error_code,
        message=message,
        technical_message="Validation failed",
        user_message="Please correct the highlighted fields and try again",
        correlation_id=correlation_id,
        field_errors=field_errors or {},
        invalid_fields=list(field_errors.keys()) if field_errors else [],
        validation_rules={},
    )


def create_rate_limit_error(
    error_code: str,
    message: str,
    limit_type: str = "requests",
    current_usage: int = 0,
    limit_threshold: int = 100,
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> RateLimitError:
    """Factory function for creating rate limit errors"""
    from datetime import datetime, timedelta

    return RateLimitError(
        error_code=error_code,
        message=message,
        technical_message=f"Rate limit exceeded for {limit_type}",
        user_message=f"Too many {limit_type}. Please wait before trying again.",
        correlation_id=correlation_id,
        context=context or {},
        limit_type=limit_type,
        current_usage=current_usage,
        limit_threshold=limit_threshold,
        reset_time=datetime.utcnow() + timedelta(minutes=5),
    )


def create_specialty_service_error(
    error_code: str,
    message: str,
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> BaseTrainingError:
    """Factory function for creating specialty service errors"""
    return BaseTrainingError(
        error_code=error_code,
        error_category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        message=message,
        technical_message="Specialty service operation failed",
        user_message="An error occurred while accessing specialty information",
        correlation_id=correlation_id,
        context=context or {},
    )


def create_session_service_error(
    error_code: str,
    message: str,
    correlation_id: str | None = None,
    context: dict[str, Any] | None = None,
) -> BaseTrainingError:
    """Factory function for creating session service errors"""
    return BaseTrainingError(
        error_code=error_code,
        error_category=ErrorCategory.SESSION_STATE,
        severity=ErrorSeverity.MEDIUM,
        message=message,
        technical_message="Session service operation failed",
        user_message="An error occurred while processing your training session",
        correlation_id=correlation_id,
        context=context or {},
    )


# HTTP status code mapping for different error types
ERROR_STATUS_CODES = {
    ErrorCategory.MEDICAL_SAFETY: 400,  # Bad Request - safety violation
    ErrorCategory.PHASE_VALIDATION: 422,  # Unprocessable Entity - validation failed
    ErrorCategory.SESSION_STATE: 409,  # Conflict - state inconsistency
    ErrorCategory.AGENT_PROCESSING: 503,  # Service Unavailable - AI processing failed
    ErrorCategory.ACCESS_CONTROL: 403,  # Forbidden - access denied
    ErrorCategory.RATE_LIMITING: 429,  # Too Many Requests - rate limited
    ErrorCategory.VALIDATION: 422,  # Unprocessable Entity - input validation
    ErrorCategory.AUTHENTICATION: 401,  # Unauthorized - auth failed
}


# Exception classes that can be raised (as opposed to Pydantic models above which are for serialization)
class PhaseValidationException(Exception):
    """Exception class that can be raised for phase validation errors"""
    
    def __init__(self, **kwargs):
        self.error_data = kwargs
        # Provide defaults for required fields
        if 'severity' not in kwargs:
            kwargs['severity'] = 'medium'
        if 'error_category' not in kwargs:
            kwargs['error_category'] = 'phase_validation'
        # Create the Pydantic model for serialization
        self.model = PhaseValidationError(**kwargs)
        super().__init__(self.model.message)
        
    def model_dump(self, **kwargs):
        """Return the Pydantic model dump for serialization"""
        return self.model.model_dump(**kwargs)


class SessionStateException(Exception):
    """Exception class that can be raised for session state errors"""
    
    def __init__(self, **kwargs):
        self.error_data = kwargs
        # Provide defaults for required fields
        if 'severity' not in kwargs:
            kwargs['severity'] = 'medium'
        if 'error_category' not in kwargs:
            kwargs['error_category'] = 'session_state'
        # Create the Pydantic model for serialization  
        self.model = SessionStateError(**kwargs)
        super().__init__(self.model.message)
        
    def model_dump(self, **kwargs):
        """Return the Pydantic model dump for serialization"""
        return self.model.model_dump(**kwargs)
