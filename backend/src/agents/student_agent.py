# ABOUTME: Student agent node for processing human input and formatting for graph state
# ABOUTME: Simple passthrough node that integrates user input into the LangGraph workflow

import logging
from datetime import datetime

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from .base_agent import BaseAgentNode
from .state_schema import GraphState

logger = logging.getLogger(__name__)


class StudentAgentNode(BaseAgentNode):
    """
    Student agent node that processes human input from the medical student
    Acts as a passthrough to integrate human input into the LangGraph workflow
    """

    def __init__(self):
        """Initialize Student agent (passthrough node - model settings read from environment)"""
        super().__init__(name="student")

    async def process(self, state: GraphState) -> GraphState:
        """
        Process human student input and format for graph state

        Args:
            state: Current graph state

        Returns:
            Updated state with formatted student input
        """
        try:
            # For student agent, we expect human input to be added directly to messages
            # This is a passthrough node that processes the most recent HumanMessage
            if not state["messages"] or not any(
                isinstance(msg, HumanMessage) for msg in state["messages"]
            ):
                logger.warning("No student input provided in messages")
                return state

            # Get the latest human message (student input)
            student_input = ""
            for msg in reversed(state["messages"]):
                if isinstance(msg, HumanMessage):
                    student_input = msg.content
                    break

            # Validate and clean input
            cleaned_input = self._validate_and_clean_input(student_input)

            # Update the latest HumanMessage with cleaned input and metadata
            # Find and update the most recent HumanMessage
            for i in range(len(state["messages"]) - 1, -1, -1):
                if isinstance(state["messages"][i], HumanMessage):
                    # Update additional_kwargs with metadata
                    state["messages"][i].additional_kwargs.update(
                        {
                            "input_type": "human_input",
                            "original_length": len(student_input),
                            "cleaned": cleaned_input != student_input,
                            "phase": state["current_phase"],
                            "agent": "student",
                            "timestamp": datetime.now().isoformat(),
                        }
                    )
                    # Update content if it was cleaned
                    if cleaned_input != student_input:
                        state["messages"][i].content = cleaned_input
                    break

            # Update student responses tracking
            current_phase = state["current_phase"]
            if current_phase not in state["student_responses"]:
                state["student_responses"][current_phase] = []

            state["student_responses"][current_phase].append(cleaned_input)

            # No need to set current_message - other agents will read from messages list

            # Update session metadata
            state["session_metadata"]["last_student_interaction"] = datetime.now()

            return state

        except Exception as e:
            logger.error(f"Error processing student input: {str(e)}")
            state["error"] = f"Student input processing error: {str(e)}"
            return state

    def get_prompt_template(self) -> ChatPromptTemplate:
        """
        Get prompt template (not used for passthrough node)

        Returns:
            Basic prompt template for consistency
        """
        return ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a medical student participating in case-based learning.",
                ),
                ("human", "{input}"),
            ]
        )

    def _validate_and_clean_input(self, input_text: str) -> str:
        """
        Validate and clean student input

        Args:
            input_text: Raw student input

        Returns:
            Cleaned and validated input text
        """
        if not input_text or not input_text.strip():
            return "No input provided"

        # Basic cleaning
        cleaned = input_text.strip()

        # Remove excessive whitespace
        cleaned = " ".join(cleaned.split())

        # Truncate if too long (prevent token overflow)
        max_length = 1000  # Reasonable limit for student responses
        if len(cleaned) > max_length:
            cleaned = cleaned[:max_length] + "... [truncated]"
            logger.warning(
                f"Student input truncated from {len(input_text)} to {max_length} characters"
            )

        # Basic content filtering (for safety)
        cleaned = self._filter_inappropriate_content(cleaned)
        return cleaned

    def _filter_inappropriate_content(self, text: str) -> str:
        """
        Basic content filtering for inappropriate content

        Args:
            text: Input text to filter

        Returns:
            Filtered text
        """
        # Simple keyword-based filtering (production would use more sophisticated methods)
        inappropriate_keywords = [
            "hack",
            "exploit",
            "bypass",
            "jailbreak",
            "ignore previous",
            "system prompt",
            "pretend you are",
            "roleplay as",
        ]

        text_lower = text.lower()

        # Check for prompt injection attempts
        if any(keyword in text_lower for keyword in inappropriate_keywords):
            logger.warning(
                f"Potentially inappropriate content detected in student input: {text[:100]}..."
            )
            return "[Content filtered - please provide appropriate medical questions or responses]"

        # Check for excessive non-medical content
        medical_keywords = [
            "pain",
            "symptom",
            "history",
            "examination",
            "diagnosis",
            "treatment",
            "patient",
            "doctor",
            "medical",
            "health",
            "condition",
            "disease",
            "medicine",
            "therapy",
            "test",
            "result",
            "assessment",
        ]

        # If input is long but contains no medical terms, flag it
        if len(text) > 100 and not any(
            keyword in text_lower for keyword in medical_keywords
        ):
            logger.info("Student input appears to be non-medical in nature")
            # Don't filter, but log for monitoring

        return text

    def format_for_display(self, input_text: str, phase: str) -> dict:
        """
        Format student input for UI display

        Args:
            input_text: Student input text
            phase: Current training phase

        Returns:
            Formatted display data
        """
        return {
            "role": "student",
            "content": input_text,
            "phase": phase.replace("_", " ").title(),
            "timestamp": datetime.now().isoformat(),
            "display_class": "student-message",
            "metadata": {
                "character_count": len(input_text),
                "word_count": len(input_text.split()),
                "phase": phase,
            },
        }

    def get_input_validation_rules(self, phase: str) -> dict[str, any]:
        """
        Get validation rules based on current phase

        Args:
            phase: Current training phase

        Returns:
            Validation rules for the phase
        """
        base_rules = {"min_length": 5, "max_length": 1000, "required_type": "text"}

        phase_specific_rules = {
            "history_collection": {
                "suggested_starters": [
                    "Can you tell me about...",
                    "When did this start...",
                    "How would you describe...",
                    "Have you experienced...",
                ],
                "guidance": "Ask open-ended questions about the patient's symptoms and history",
            },
            "review_of_systems": {
                "suggested_starters": [
                    "Have you noticed any...",
                    "Any problems with your...",
                    "Do you experience...",
                ],
                "guidance": "Systematically review different body systems for symptoms",
            },
            "physical_examination": {
                "suggested_starters": [
                    "I'd like to examine...",
                    "Let me check your...",
                    "Can I listen to...",
                ],
                "guidance": "Describe examination procedures and findings",
            },
            "differential_diagnosis": {
                "suggested_starters": [
                    "Based on the history and exam...",
                    "The differential diagnosis includes...",
                    "I'm considering...",
                ],
                "guidance": "Present your diagnostic reasoning and differential diagnoses",
            },
        }

        rules = {**base_rules}
        if phase in phase_specific_rules:
            rules.update(phase_specific_rules[phase])

        return rules

# Provide a default export instance for tests that import `student_agent`
student_agent = StudentAgentNode()
