# ABOUTME: Centralized error handling for medical training agents
# ABOUTME: Provides graceful fallbacks, retry logic, and consistent error management

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from typing import Any

from .state_schema import GraphState

logger = logging.getLogger(__name__)


class ErrorSeverity(str, Enum):
    """Error severity levels for medical training system"""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentErrorType(str, Enum):
    """Types of errors that can occur in agent processing"""

    LLM_TIMEOUT = "llm_timeout"
    LLM_RATE_LIMIT = "llm_rate_limit"
    LLM_INVALID_RESPONSE = "llm_invalid_response"
    STATE_VALIDATION = "state_validation"
    MEDICAL_SAFETY = "medical_safety"
    TOOL_EXECUTION = "tool_execution"
    NETWORK_ERROR = "network_error"
    AUTHENTICATION = "authentication"
    PERMISSION_DENIED = "permission_denied"
    UNKNOWN = "unknown"


class AgentError(Exception):
    """Base exception for agent-related errors"""

    def __init__(
        self,
        message: str,
        error_type: AgentErrorType = AgentErrorType.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        recoverable: bool = True,
        context: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.error_type = error_type
        self.severity = severity
        self.recoverable = recoverable
        self.context = context or {}
        self.timestamp = datetime.now()


class MedicalSafetyError(AgentError):
    """Critical error for medical safety violations"""

    def __init__(self, message: str, context: dict[str, Any] | None = None):
        super().__init__(
            message,
            error_type=AgentErrorType.MEDICAL_SAFETY,
            severity=ErrorSeverity.CRITICAL,
            recoverable=False,
            context=context,
        )


class RetryConfig:
    """Configuration for retry logic"""

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        exponential_backoff: bool = True,
        jitter: bool = True,
    ):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_backoff = exponential_backoff
        self.jitter = jitter


class AgentErrorHandler:
    """
    Centralized error handling for medical training agents.
    Provides retry logic, fallback responses, and consistent error management.
    """

    def __init__(self):
        """Initialize error handler with default configurations"""
        self.retry_configs = self._initialize_retry_configs()
        self.fallback_responses = self._initialize_fallback_responses()
        self.error_counts: dict[str, int] = {}
        self.error_history: list[dict[str, Any]] = []

    def _initialize_retry_configs(self) -> dict[AgentErrorType, RetryConfig]:
        """Initialize retry configurations for different error types"""
        return {
            AgentErrorType.LLM_TIMEOUT: RetryConfig(
                max_attempts=3, base_delay=2.0, max_delay=20.0
            ),
            AgentErrorType.LLM_RATE_LIMIT: RetryConfig(
                max_attempts=5, base_delay=5.0, max_delay=60.0
            ),
            AgentErrorType.LLM_INVALID_RESPONSE: RetryConfig(
                max_attempts=2, base_delay=1.0, max_delay=5.0
            ),
            AgentErrorType.NETWORK_ERROR: RetryConfig(
                max_attempts=3, base_delay=1.0, max_delay=10.0
            ),
            AgentErrorType.TOOL_EXECUTION: RetryConfig(
                max_attempts=2, base_delay=0.5, max_delay=2.0
            ),
            # Non-retryable errors
            AgentErrorType.MEDICAL_SAFETY: RetryConfig(max_attempts=1),
            AgentErrorType.PERMISSION_DENIED: RetryConfig(max_attempts=1),
            AgentErrorType.AUTHENTICATION: RetryConfig(max_attempts=1),
        }

    def _initialize_fallback_responses(self) -> dict[str, str]:
        """Initialize fallback responses for different agent types"""
        return {
            "patient": "I need to pause for a moment. Let me think about how to respond appropriately to your question.",
            "trainer": "I notice there may be a technical issue. Let's continue with your current understanding. What would you like to focus on next?",
            "student": "I'm experiencing a technical difficulty. Please let me know if you'd like me to try again or if you have additional questions.",
            "system": "A system error occurred. The session is being maintained and you can continue your training.",
        }

    def classify_error(self, error: Exception) -> AgentErrorType:
        """Classify an exception into an AgentErrorType"""
        error_str = str(error).lower()
        type(error).__name__.lower()

        # Classify based on error message content
        if any(keyword in error_str for keyword in ["timeout", "timed out"]):
            return AgentErrorType.LLM_TIMEOUT
        elif any(
            keyword in error_str
            for keyword in ["rate limit", "too many requests", "429"]
        ):
            return AgentErrorType.LLM_RATE_LIMIT
        elif any(
            keyword in error_str for keyword in ["invalid response", "json", "parsing"]
        ):
            return AgentErrorType.LLM_INVALID_RESPONSE
        elif any(
            keyword in error_str
            for keyword in ["network", "connection", "dns", "502", "503"]
        ):
            return AgentErrorType.NETWORK_ERROR
        elif any(
            keyword in error_str
            for keyword in ["unauthorized", "401", "authentication"]
        ):
            return AgentErrorType.AUTHENTICATION
        elif any(
            keyword in error_str for keyword in ["forbidden", "403", "permission"]
        ):
            return AgentErrorType.PERMISSION_DENIED
        elif any(
            keyword in error_str
            for keyword in ["medical safety", "dangerous", "harmful"]
        ):
            return AgentErrorType.MEDICAL_SAFETY
        elif any(keyword in error_str for keyword in ["tool", "function call"]):
            return AgentErrorType.TOOL_EXECUTION
        elif any(keyword in error_str for keyword in ["state", "validation", "schema"]):
            return AgentErrorType.STATE_VALIDATION
        else:
            return AgentErrorType.UNKNOWN

    def determine_severity(
        self, error_type: AgentErrorType, context: dict[str, Any]
    ) -> ErrorSeverity:
        """Determine error severity based on type and context"""
        if error_type == AgentErrorType.MEDICAL_SAFETY:
            return ErrorSeverity.CRITICAL
        elif error_type in [
            AgentErrorType.AUTHENTICATION,
            AgentErrorType.PERMISSION_DENIED,
        ]:
            return ErrorSeverity.HIGH
        elif error_type in [AgentErrorType.LLM_TIMEOUT, AgentErrorType.NETWORK_ERROR]:
            return ErrorSeverity.MEDIUM
        else:
            return ErrorSeverity.LOW

    async def handle_agent_error(
        self,
        error: Exception,
        agent_name: str,
        state: GraphState,
        operation: str,
        context: dict[str, Any] | None = None,
    ) -> GraphState:
        """
        Handle agent error with appropriate recovery strategy

        Args:
            error: The exception that occurred
            agent_name: Name of the agent that failed
            state: Current graph state
            operation: Name of the operation that failed
            context: Additional error context

        Returns:
            Updated state with error handling applied
        """
        try:
            # Classify and analyze error
            error_type = self.classify_error(error)
            severity = self.determine_severity(error_type, context or {})

            # Create structured error
            agent_error = AgentError(
                message=str(error),
                error_type=error_type,
                severity=severity,
                recoverable=error_type
                not in [
                    AgentErrorType.MEDICAL_SAFETY,
                    AgentErrorType.PERMISSION_DENIED,
                    AgentErrorType.AUTHENTICATION,
                ],
                context={
                    "agent_name": agent_name,
                    "operation": operation,
                    "session_id": state.get("session_id"),
                    **(context or {}),
                },
            )

            # Log error
            self._log_error(agent_error)

            # Track error statistics
            self._track_error(agent_error)

            # Apply recovery strategy
            state = await self._apply_recovery_strategy(agent_error, state)

            return state

        except Exception as recovery_error:
            logger.critical(f"Error handler failed: {str(recovery_error)}")
            return self._apply_emergency_fallback(state, str(error))

    async def _apply_recovery_strategy(
        self, error: AgentError, state: GraphState
    ) -> GraphState:
        """Apply appropriate recovery strategy based on error type and severity"""

        if error.severity == ErrorSeverity.CRITICAL:
            return self._handle_critical_error(error, state)

        elif error.recoverable:
            return await self._attempt_recovery(error, state)

        else:
            return self._apply_graceful_fallback(error, state)

    def _handle_critical_error(
        self, error: AgentError, state: GraphState
    ) -> GraphState:
        """Handle critical errors (medical safety violations)"""
        logger.critical(f"Critical error in medical training: {error.message}")

        # Immediately suspend session for medical safety
        state["error"] = f"Critical medical safety error: {error.message}"
        state["session_suspended"] = True
        state["requires_human_review"] = True

        # Add safety message to conversation
        safety_message = (
            "This session has been paused due to a medical safety concern. "
            "A qualified instructor will review this interaction shortly."
        )

        if "conversation_history" not in state:
            state["conversation_history"] = []

        state["conversation_history"].append(
            {
                "role": "system",
                "content": safety_message,
                "timestamp": error.timestamp.isoformat(),
                "error_type": error.error_type.value,
            }
        )

        return state

    async def _attempt_recovery(
        self, error: AgentError, state: GraphState
    ) -> GraphState:
        """Attempt recovery for recoverable errors using retry logic"""
        error_key = (
            f"{error.error_type.value}_{error.context.get('agent_name', 'unknown')}"
        )

        if error_key not in self.error_counts:
            self.error_counts[error_key] = 0

        self.error_counts[error_key] += 1
        retry_config = self.retry_configs.get(error.error_type, RetryConfig())

        if self.error_counts[error_key] <= retry_config.max_attempts:
            # Calculate delay with exponential backoff
            delay = self._calculate_retry_delay(
                self.error_counts[error_key], retry_config
            )

            logger.info(
                f"Retrying after {delay:.2f}s (attempt {self.error_counts[error_key]}/{retry_config.max_attempts})"
            )

            await asyncio.sleep(delay)

            # Mark for retry
            state["retry_requested"] = True
            state["retry_delay"] = delay
            state["retry_attempt"] = self.error_counts[error_key]

        else:
            # Exceeded retry attempts
            logger.warning(f"Exceeded retry attempts for {error_key}")
            state = self._apply_graceful_fallback(error, state)

        return state

    def _apply_graceful_fallback(
        self, error: AgentError, state: GraphState
    ) -> GraphState:
        """Apply graceful fallback response"""
        agent_name = error.context.get("agent_name", "system")
        fallback_message = self.fallback_responses.get(
            agent_name, self.fallback_responses["system"]
        )

        # Add fallback message to conversation
        if "conversation_history" not in state:
            state["conversation_history"] = []

        state["conversation_history"].append(
            {
                "role": agent_name,
                "content": fallback_message,
                "timestamp": error.timestamp.isoformat(),
                "is_fallback": True,
                "error_type": error.error_type.value,
            }
        )

        # Mark error in state for monitoring
        state["last_error"] = {
            "type": error.error_type.value,
            "severity": error.severity.value,
            "message": error.message,
            "timestamp": error.timestamp.isoformat(),
            "agent": agent_name,
        }

        logger.info(
            f"Applied graceful fallback for {agent_name}: {error.error_type.value}"
        )

        return state

    def _apply_emergency_fallback(
        self, state: GraphState, error_message: str
    ) -> GraphState:
        """Emergency fallback when error handler itself fails"""
        state["error"] = f"System error: {error_message}"
        state["emergency_fallback"] = True

        emergency_message = (
            "I'm experiencing technical difficulties. Please let me know "
            "if you'd like to continue or if you need assistance."
        )

        if "conversation_history" not in state:
            state["conversation_history"] = []

        state["conversation_history"].append(
            {
                "role": "system",
                "content": emergency_message,
                "timestamp": datetime.now().isoformat(),
                "is_emergency_fallback": True,
            }
        )

        return state

    def _calculate_retry_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate retry delay with exponential backoff and jitter"""
        if config.exponential_backoff:
            delay = config.base_delay * (2 ** (attempt - 1))
        else:
            delay = config.base_delay

        # Apply maximum delay limit
        delay = min(delay, config.max_delay)

        # Add jitter to prevent thundering herd
        if config.jitter:
            import random

            jitter_amount = delay * 0.1  # 10% jitter
            delay += random.uniform(-jitter_amount, jitter_amount)

        return max(0.1, delay)  # Minimum 100ms delay

    def _log_error(self, error: AgentError) -> None:
        """Log error with appropriate level based on severity"""
        log_context = {
            "error_type": error.error_type.value,
            "severity": error.severity.value,
            "recoverable": error.recoverable,
            "agent": error.context.get("agent_name"),
            "operation": error.context.get("operation"),
            "session_id": error.context.get("session_id"),
        }

        log_message = f"Agent error: {error.message}"

        if error.severity == ErrorSeverity.CRITICAL:
            logger.critical(log_message, extra=log_context)
        elif error.severity == ErrorSeverity.HIGH:
            logger.error(log_message, extra=log_context)
        elif error.severity == ErrorSeverity.MEDIUM:
            logger.warning(log_message, extra=log_context)
        else:
            logger.info(log_message, extra=log_context)

    def _track_error(self, error: AgentError) -> None:
        """Track error for monitoring and analytics"""
        error_record = {
            "timestamp": error.timestamp.isoformat(),
            "error_type": error.error_type.value,
            "severity": error.severity.value,
            "message": error.message,
            "agent": error.context.get("agent_name"),
            "session_id": error.context.get("session_id"),
            "recoverable": error.recoverable,
        }

        self.error_history.append(error_record)

        # Keep only last 1000 errors to prevent memory growth
        if len(self.error_history) > 1000:
            self.error_history = self.error_history[-1000:]

    def get_error_statistics(self) -> dict[str, Any]:
        """Get error statistics for monitoring"""
        if not self.error_history:
            return {"total_errors": 0}

        recent_errors = [
            e
            for e in self.error_history
            if datetime.fromisoformat(e["timestamp"])
            > datetime.now() - timedelta(hours=24)
        ]

        error_types = {}
        severity_counts = {}

        for error in recent_errors:
            error_types[error["error_type"]] = (
                error_types.get(error["error_type"], 0) + 1
            )
            severity_counts[error["severity"]] = (
                severity_counts.get(error["severity"], 0) + 1
            )

        return {
            "total_errors": len(self.error_history),
            "recent_errors_24h": len(recent_errors),
            "error_types": error_types,
            "severity_distribution": severity_counts,
            "retry_counts": dict(self.error_counts),
        }

    def reset_error_counts(self) -> None:
        """Reset error counts (useful for testing or maintenance)"""
        self.error_counts.clear()
        logger.info("Error counts reset")


def with_error_handling(
    agent_name: str, operation: str, error_handler: AgentErrorHandler | None = None
):
    """
    Decorator for agent methods to automatically handle errors

    Args:
        agent_name: Name of the agent
        operation: Name of the operation being performed
        error_handler: Error handler instance (uses global if None)
    """

    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(self, state: GraphState, *args, **kwargs):
            handler = error_handler or global_error_handler

            try:
                return await func(self, state, *args, **kwargs)
            except Exception as e:
                logger.error(f"Error in {agent_name}.{operation}: {str(e)}")
                return await handler.handle_agent_error(
                    error=e,
                    agent_name=agent_name,
                    state=state,
                    operation=operation,
                    context={"method": func.__name__, "args": str(args)[:200]},
                )

        return wrapper

    return decorator


# Global error handler instance
global_error_handler = AgentErrorHandler()
