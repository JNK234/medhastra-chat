# ABOUTME: Base agent node interface for standardized LangGraph node implementation
# ABOUTME: Provides common functionality for Patient, Trainer, and Student agents

import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from ..services.phase_manager import PhaseManager
from .state_schema import GraphState, TrainingPhase

logger = logging.getLogger(__name__)


def create_llm(
    provider: str | None = None,
    model_name: str | None = None,
    temperature: float | None = None,
    streaming: bool | None = None,
) -> BaseChatModel:
    """
    Factory function to create LLM instances with multiple provider support
    All configuration is read from environment variables for centralized management.

    Args:
        provider: LLM provider override. Defaults to LLM_PROVIDER env var.
        model_name: Model name override. Defaults to LLM_MODEL_NAME env var.
        temperature: Temperature override. Defaults to LLM_TEMPERATURE env var.
        streaming: Streaming override. Defaults to LLM_STREAMING env var.

    Returns:
        Configured LLM instance

    Raises:
        ValueError: If provider is not supported
        ImportError: If provider package is not installed
    """
    # Get all configuration from environment variables with fallbacks
    provider = provider or os.getenv("LLM_PROVIDER", "openai").lower()
    model_name = model_name or os.getenv("LLM_MODEL_NAME", "gpt-3.5-turbo")
    temperature = (
        temperature
        if temperature is not None
        else float(os.getenv("LLM_TEMPERATURE", "0.7"))
    )
    streaming = (
        streaming
        if streaming is not None
        else os.getenv("LLM_STREAMING", "true").lower() == "true"
    )

    if provider == "openai":
        return ChatOpenAI(
            model=model_name, temperature=temperature, streaming=streaming
        )
    elif provider == "anthropic":
        try:
            from langchain_anthropic import ChatAnthropic

            return ChatAnthropic(
                model=model_name, temperature=temperature, streaming=streaming
            )
        except ImportError as e:
            raise ImportError(
                "langchain-anthropic package required for Anthropic provider. "
                "Install with: pip install langchain-anthropic"
            ) from e
    elif provider == "google":
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                model=model_name, temperature=temperature, streaming=streaming
            )
        except ImportError as e:
            raise ImportError(
                "langchain-google-genai package required for Google provider. "
                "Install with: pip install langchain-google-genai"
            ) from e
    else:
        raise ValueError(
            f"Unsupported LLM provider: {provider}. "
            "Supported providers: openai, anthropic, google"
        )


class BaseAgentNode(ABC):
    """Base class for all agent nodes in the medical training system"""

    def __init__(self, name: str):
        """
        Initialize base agent node
        LLM configuration is read from environment variables.

        Args:
            name: Agent name (patient, trainer, student)
        """
        self.name = name

        # Store environment-based configuration for reference
        self.model_name = os.getenv("LLM_MODEL_NAME", "gpt-3.5-turbo")
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0.7"))
        self.streaming = os.getenv("LLM_STREAMING", "true").lower() == "true"

        # Initialize LLM using factory function (reads from environment)
        self.llm = create_llm()

        # Initialize shared phase manager service
        self.phase_manager = PhaseManager()

    @abstractmethod
    async def process(self, state: GraphState) -> GraphState:
        """
        Process the current state and return updated state

        Args:
            state: Current graph state

        Returns:
            Updated graph state
        """
        pass

    @abstractmethod
    def get_prompt_template(self) -> ChatPromptTemplate:
        """
        Get the prompt template for this agent

        Returns:
            ChatPromptTemplate for the agent
        """
        pass

    async def generate_response(
        self, state: GraphState, system_prompt: str, user_input: str | None = None
    ) -> str:
        """
        Generate agent response using LLM

        Args:
            state: Current graph state
            system_prompt: System prompt for the agent
            user_input: Optional user input to respond to

        Returns:
            Generated response text
        """
        try:
            # Build conversation history for context
            messages = self._build_message_history(state, system_prompt, user_input)

            # Generate response
            if self.streaming:
                response = ""
                async for chunk in self.llm.astream(messages):
                    response += chunk.content
            else:
                result = await self.llm.ainvoke(messages)
                response = result.content

            return response

        except Exception as e:
            logger.error(f"Error generating response in {self.name}: {str(e)}")
            raise

    def _build_message_history(
        self, state: GraphState, system_prompt: str, user_input: str | None = None
    ) -> list[BaseMessage]:
        """
        Build message history for LLM context using BaseMessage

        Args:
            state: Current graph state
            system_prompt: System prompt
            user_input: Optional user input

        Returns:
            List of BaseMessages for LLM
        """
        messages = [SystemMessage(content=system_prompt)]

        # Add recent conversation history (last 10 messages for context window)
        recent_messages = (
            state["messages"][-10:]
            if len(state["messages"]) > 10
            else state["messages"]
        )
        messages.extend(recent_messages)

        # Add current user input if provided
        if user_input:
            messages.append(HumanMessage(content=user_input))

        return messages

    def add_message_to_history(
        self,
        state: GraphState,
        content: str,
        role: str,
        metadata: dict[str, any] | None = None,
    ) -> GraphState:
        """
        Add a message to conversation history using BaseMessage

        Args:
            state: Current graph state
            content: Message content
            role: Message role (patient, student, trainer, system)
            metadata: Optional metadata for the message

        Returns:
            Updated graph state
        """
        # Create appropriate BaseMessage based on role
        additional_kwargs = {
            "phase": state["current_phase"],
            "timestamp": datetime.now().isoformat(),
            "agent": role,
            **(metadata or {}),
        }

        if role == "student":
            message = HumanMessage(content=content, additional_kwargs=additional_kwargs)
        elif role == "system":
            message = SystemMessage(
                content=content, additional_kwargs=additional_kwargs
            )
        else:  # patient, trainer
            message = AIMessage(
                content=content, additional_kwargs=additional_kwargs, name=role
            )

        state["messages"].append(message)
        state["updated_at"] = datetime.now()

        return state

    def should_transition_phase(self, state: GraphState) -> bool:
        """
        Check if phase transition should occur using PhaseManager service

        Args:
            state: Current graph state

        Returns:
            True if phase should transition
        """
        return self.phase_manager.can_advance_to_next_phase(state)

    def get_next_phase(self, current_phase: TrainingPhase) -> TrainingPhase | None:
        """
        Get the next training phase in sequence using PhaseManager service

        Args:
            current_phase: Current training phase

        Returns:
            Next phase or None if at the end
        """
        return self.phase_manager.get_next_phase(current_phase)

    def calculate_phase_score(
        self, key_points_covered: list[str], missed_points: list[str]
    ) -> float:
        """
        Calculate score for a phase based on coverage using PhaseManager service

        Args:
            key_points_covered: Points successfully covered
            missed_points: Points that were missed

        Returns:
            Score between 0.0 and 1.0
        """
        return self.phase_manager.calculate_phase_score(
            key_points_covered, missed_points
        )
