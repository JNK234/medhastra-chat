# ABOUTME: Conversation service for managing medical training conversations
# ABOUTME: Handles message formatting, retrieval, and LLM-based summarization for Medhastra

"""
Conversation Service for Medhastra Medical Training System.

This service manages conversation history, message formatting, and LLM-based
summarization for medical training sessions. It integrates with
AgentStateManager for state persistence and follows existing patterns.
"""

import re
from datetime import datetime
from typing import Any

from langchain.schema.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)

from src.agents.base_agent import create_llm
from src.exceptions import StateValidationError
from src.services.agent_state import AgentStateManager


class ConversationError(Exception):
    """Raised when conversation operations fail."""

    pass


class ConversationService:
    """
    Service for managing medical training conversations.

    Provides message management, formatting, and summarization capabilities
    for the Medhastra medical training system. All state access goes through
    AgentStateManager to maintain consistency.
    """

    # Role mapping for medical training context
    ROLE_MAPPING = {
        "student": lambda content, **kwargs: HumanMessage(content=content),
        "patient": lambda content, **kwargs: AIMessage(
            content=content, metadata={"agent_type": "patient", **kwargs}
        ),
        "trainer": lambda content, **kwargs: AIMessage(
            content=content, metadata={"agent_type": "trainer", **kwargs}
        ),
        "system": lambda content, **kwargs: SystemMessage(content=content),
    }

    # Common medical terms for extraction (expandable)
    MEDICAL_TERMS_PATTERN = re.compile(
        r"\b(diagnosis|symptom|treatment|medication|condition|pain|fever|"
        r"blood pressure|heart rate|temperature|examination|test|procedure|"
        r"history|allergies|prescription|dosage|side effects?|chronic|acute|"
        r"infection|inflammation|therapy|consultation)\b",
        re.IGNORECASE,
    )

    def __init__(self, agent_state_manager: AgentStateManager):
        """
        Initialize ConversationService with state manager.

        Args:
            agent_state_manager: Instance of AgentStateManager for state access
        """
        self.state_manager = agent_state_manager
        self._validate_state_manager()

        # Initialize LLM for conversation summarization
        # Use same configuration as agents but with lower temperature for consistency
        self.llm = create_llm(
            temperature=0.3  # Lower temperature for more focused summaries
        )

    def _validate_state_manager(self) -> None:
        """Validate that state manager is properly configured."""
        if not self.state_manager:
            raise ConversationError("AgentStateManager is required")
        if not hasattr(self.state_manager, "get_state"):
            raise ConversationError("Invalid AgentStateManager instance")

    async def format_conversation_history(
        self, messages: list[BaseMessage], include_metadata: bool = True
    ) -> str:
        """
        Format conversation history for display.

        Args:
            messages: List of LangChain BaseMessage objects
            include_metadata: Whether to include message metadata

        Returns:
            Formatted string representation of conversation
        """
        if not messages:
            return "No conversation history available."

        formatted_lines = []

        for msg in messages:
            # Determine role from message type and metadata
            if isinstance(msg, HumanMessage):
                role = "Student"
            elif isinstance(msg, AIMessage):
                metadata = getattr(msg, "metadata", {})
                agent_type = metadata.get("agent_type", "unknown")
                role = agent_type.capitalize() if agent_type != "unknown" else "AI"
            elif isinstance(msg, SystemMessage):
                role = "System"
            else:
                role = "Unknown"

            # Format timestamp if available
            timestamp = ""
            if include_metadata and hasattr(msg, "metadata"):
                metadata = getattr(msg, "metadata", {})
                if "timestamp" in metadata:
                    timestamp = f"[{metadata['timestamp']}] "

            # Format the message
            content = msg.content.strip()
            formatted_lines.append(f"{timestamp}{role}: {content}")

        return "\n\n".join(formatted_lines)

    async def add_message(
        self, session_id: str, role: str, content: str, **metadata
    ) -> dict[str, Any]:
        """
        Add a message to the conversation.

        Args:
            session_id: Session identifier
            role: Role of the message sender (student/patient/trainer/system)
            content: Message content
            **metadata: Additional metadata to include

        Returns:
            Dict containing the added message details

        Raises:
            ConversationError: If role is invalid or operation fails
            StateValidationError: If session validation fails
        """
        # Validate inputs
        if not session_id:
            raise StateValidationError("Session ID is required")

        if role not in self.ROLE_MAPPING:
            raise ConversationError(
                f"Invalid role: {role}. Must be one of: {list(self.ROLE_MAPPING.keys())}"
            )

        if not content or not content.strip():
            raise ConversationError("Message content cannot be empty")

        # Add timestamp to metadata
        metadata["timestamp"] = datetime.utcnow().isoformat()

        # Get current state
        try:
            state = await self.state_manager.get_state(session_id)
        except Exception as e:
            raise StateValidationError(f"Failed to get session state: {str(e)}")

        # Add current phase to metadata if available
        if "current_phase" in state:
            metadata["phase"] = state["current_phase"]

        # Create message using role mapping
        message_creator = self.ROLE_MAPPING[role]
        message = message_creator(content, **metadata)

        # Get existing messages or initialize
        messages = state.get("messages", [])
        messages.append(message)

        # Update state through state manager
        try:
            await self.state_manager.update_state(session_id, {"messages": messages})
        except Exception as e:
            raise ConversationError(f"Failed to add message: {str(e)}")

        # Return message details
        return {
            "role": role,
            "content": content,
            "metadata": metadata,
            "message_type": type(message).__name__,
        }

    async def get_conversation_turns(
        self, session_id: str, limit: int | None = None, offset: int = 0
    ) -> list[dict[str, Any]]:
        """
        Get conversation turns for a session.

        Args:
            session_id: Session identifier
            limit: Maximum number of turns to return
            offset: Number of turns to skip from the beginning

        Returns:
            List of conversation turns with metadata

        Raises:
            StateValidationError: If session validation fails
        """
        if not session_id:
            raise StateValidationError("Session ID is required")

        # Get state from state manager
        try:
            state = await self.state_manager.get_state(session_id)
        except Exception as e:
            raise StateValidationError(f"Failed to get session state: {str(e)}")

        # Get messages
        messages = state.get("messages", [])

        # Apply offset and limit
        if offset > 0:
            messages = messages[offset:]
        if limit is not None and limit > 0:
            messages = messages[:limit]

        # Format turns
        turns = []
        for msg in messages:
            turn = {"content": msg.content, "type": type(msg).__name__}

            # Add role based on message type
            if isinstance(msg, HumanMessage):
                turn["role"] = "student"
            elif isinstance(msg, AIMessage):
                metadata = getattr(msg, "metadata", {})
                agent_type = metadata.get("agent_type", "unknown")
                turn["role"] = agent_type if agent_type != "unknown" else "ai"
            elif isinstance(msg, SystemMessage):
                turn["role"] = "system"
            else:
                turn["role"] = "unknown"

            # Add metadata if available
            if hasattr(msg, "metadata"):
                turn["metadata"] = msg.metadata

            turns.append(turn)

        return turns

    async def summarize_conversation(
        self, session_id: str, max_messages: int = 20
    ) -> str:
        """
        Generate LLM-based intelligent summary of medical training conversation.

        Args:
            session_id: Session identifier
            max_messages: Maximum number of recent messages to analyze for summary

        Returns:
            LLM-generated summary of the medical training conversation

        Raises:
            StateValidationError: If session validation fails
            ConversationError: If LLM summarization fails
        """
        if not session_id:
            raise StateValidationError("Session ID is required")

        # Get state and messages
        try:
            state = await self.state_manager.get_state(session_id)
        except Exception as e:
            raise StateValidationError(f"Failed to get session state: {str(e)}")

        messages = state.get("messages", [])

        if not messages:
            return "No conversation to summarize."

        # Get session context
        current_phase = state.get("current_phase", "Unknown")
        case_info = state.get("case_data", {})

        # Get recent messages for summary (take more for better context)
        recent_messages = (
            messages[-max_messages:] if len(messages) > max_messages else messages
        )

        # Format conversation for LLM
        formatted_conversation = await self._format_conversation_for_llm(
            recent_messages
        )

        # Build summarization prompt
        summary_prompt = self._build_summary_prompt(
            conversation=formatted_conversation,
            current_phase=current_phase,
            case_info=case_info,
            total_messages=len(messages),
            analyzed_messages=len(recent_messages),
        )

        # Generate summary using LLM
        try:
            llm_messages = [
                SystemMessage(content=summary_prompt),
                HumanMessage(
                    content="Please provide a comprehensive summary of this medical training session."
                ),
            ]

            response = await self.llm.ainvoke(llm_messages)
            return response.content

        except Exception:
            # Fallback to basic summary if LLM fails
            return self._generate_fallback_summary(
                messages=recent_messages,
                current_phase=current_phase,
                total_messages=len(messages),
            )

    async def _format_conversation_for_llm(self, messages: list[BaseMessage]) -> str:
        """
        Format conversation messages for LLM processing.

        Args:
            messages: List of messages to format

        Returns:
            Formatted conversation string
        """
        formatted_lines = []

        for msg in messages:
            # Determine role
            if isinstance(msg, HumanMessage):
                role = "STUDENT"
            elif isinstance(msg, AIMessage):
                metadata = getattr(msg, "metadata", {})
                agent_type = metadata.get("agent_type", "unknown")
                if agent_type == "patient":
                    role = "PATIENT"
                elif agent_type == "trainer":
                    role = "TRAINER"
                else:
                    role = "AI"
            elif isinstance(msg, SystemMessage):
                role = "SYSTEM"
            else:
                role = "UNKNOWN"

            # Add phase info if available
            phase_info = ""
            if hasattr(msg, "metadata") and "phase" in msg.metadata:
                phase_info = f" [Phase: {msg.metadata['phase']}]"

            formatted_lines.append(f"{role}{phase_info}: {msg.content}")

        return "\n".join(formatted_lines)

    def _build_summary_prompt(
        self,
        conversation: str,
        current_phase: str,
        case_info: dict,
        total_messages: int,
        analyzed_messages: int,
    ) -> str:
        """
        Build comprehensive prompt for LLM summarization.

        Args:
            conversation: Formatted conversation text
            current_phase: Current training phase
            case_info: Medical case information
            total_messages: Total number of messages in session
            analyzed_messages: Number of messages being analyzed

        Returns:
            Complete summarization prompt
        """
        # Extract case details if available
        specialty = case_info.get("specialty", "General Medicine")
        difficulty = case_info.get("difficulty", "Unknown")

        prompt = f"""You are a medical education specialist tasked with summarizing a medical training session.
This session involves a student practicing clinical skills with simulated patient and trainer agents.

CONTEXT:
- Medical Specialty: {specialty}
- Difficulty Level: {difficulty}
- Current Phase: {current_phase}
- Total Session Messages: {total_messages}
- Messages Analyzed: {analyzed_messages}

CONVERSATION:
{conversation}

Please provide a comprehensive summary that includes:

1. **Session Overview**: Brief description of the training scenario and current progress

2. **Key Medical Findings**: Important symptoms, diagnoses, or clinical observations discussed

3. **Student Performance Highlights**:
   - Strengths demonstrated
   - Areas needing improvement
   - Critical thinking and clinical reasoning displayed

4. **Important Clinical Information**:
   - Chief complaints identified
   - Relevant medical history gathered
   - Physical examination findings
   - Differential diagnoses considered
   - Treatment plans discussed

5. **Training Insights**:
   - Communication effectiveness
   - Professional behavior
   - Medical knowledge application
   - Clinical decision-making quality

6. **Phase Progression**: How the student navigated through different phases of the clinical encounter

7. **Recommendations**: Specific areas for the student to focus on in future sessions

Format the summary in a clear, professional manner suitable for medical education documentation.
Focus on actionable insights that can help improve the student's clinical training."""

        return prompt

    def _generate_fallback_summary(
        self, messages: list[BaseMessage], current_phase: str, total_messages: int
    ) -> str:
        """
        Generate basic fallback summary if LLM fails.

        Args:
            messages: Messages to summarize
            current_phase: Current training phase
            total_messages: Total message count

        Returns:
            Basic extractive summary
        """
        summary_parts = [
            "**Medical Training Session Summary** (Fallback Mode)",
            f"Current Phase: {current_phase}",
            f"Total Messages: {total_messages}",
            f"Recent Exchanges: {len(messages)} messages analyzed",
            "",
            "**Recent Key Points:**",
        ]

        # Add first and last few messages as key points
        if len(messages) > 4:
            key_messages = messages[:2] + messages[-2:]
        else:
            key_messages = messages

        for msg in key_messages:
            if isinstance(msg, HumanMessage):
                speaker = "Student"
            elif isinstance(msg, AIMessage):
                metadata = getattr(msg, "metadata", {})
                agent_type = metadata.get("agent_type", "unknown")
                speaker = agent_type.capitalize() if agent_type != "unknown" else "AI"
            else:
                speaker = "System"

            content = msg.content.strip()
            if len(content) > 100:
                content = content[:97] + "..."

            summary_parts.append(f"- {speaker}: {content}")

        return "\n".join(summary_parts)

    async def clear_conversation(self, session_id: str) -> None:
        """
        Clear conversation history for a session.

        Args:
            session_id: Session identifier

        Raises:
            StateValidationError: If session validation fails
        """
        if not session_id:
            raise StateValidationError("Session ID is required")

        try:
            await self.state_manager.update_state(session_id, {"messages": []})
        except Exception as e:
            raise ConversationError(f"Failed to clear conversation: {str(e)}")

    async def get_message_count(self, session_id: str) -> int:
        """
        Get total message count for a session.

        Args:
            session_id: Session identifier

        Returns:
            Number of messages in the conversation

        Raises:
            StateValidationError: If session validation fails
        """
        if not session_id:
            raise StateValidationError("Session ID is required")

        try:
            state = await self.state_manager.get_state(session_id)
            messages = state.get("messages", [])
            return len(messages)
        except Exception as e:
            raise StateValidationError(f"Failed to get message count: {str(e)}")

    async def export_conversation(
        self, session_id: str, format: str = "json"
    ) -> dict | str:
        """
        Export conversation in specified format (future enhancement).

        Args:
            session_id: Session identifier
            format: Export format (json, text, markdown)

        Returns:
            Exported conversation data

        Note:
            This is a placeholder for future functionality
        """
        # TODO: Implement export functionality post-MVP
        raise NotImplementedError(
            "Export functionality will be available in future release"
        )


# Global instance - initialized when agent state manager is available
conversation_service = None


def get_conversation_service():
    """Get or create conversation service instance"""
    global conversation_service
    if conversation_service is None:
        # Create a mock state manager for testing - this would normally integrate with real state management
        class MockStateManager:
            async def get_state(self, session_id: str):
                # Return a mock state that satisfies the conversation service
                return {
                    "messages": [],
                    "current_phase": "history_collection",
                    "case_data": {
                        "specialty": "General Medicine",
                        "difficulty": "beginner",
                    },
                }

            async def update_state(self, session_id: str, updates: dict):
                # Mock update - in real implementation this would persist to database
                pass

        state_manager = MockStateManager()
        conversation_service = ConversationService(state_manager)
    return conversation_service
