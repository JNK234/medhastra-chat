# ABOUTME: Core exception classes for Medhastra medical training system
# ABOUTME: Provides consistent error handling for validation, state management, and service operations


class MedhastraException(Exception):
    """Base exception class for all Medhastra-specific errors"""

    pass


class StateValidationError(MedhastraException):
    """Raised when session state validation fails"""

    pass


class ServiceError(MedhastraException):
    """Raised when service operations fail"""

    pass


class AgentExecutionError(MedhastraException):
    """Raised when agent execution encounters errors"""

    pass


class SessionNotFoundError(MedhastraException):
    """Raised when a session cannot be found"""

    pass


class ConversationError(MedhastraException):
    """Raised when conversation operations fail"""

    pass
