# ABOUTME: Unit tests for conversation service with LLM-based summarization
# ABOUTME: Tests message handling, formatting, and LLM summarization for medical training

from unittest.mock import AsyncMock, Mock, patch

import pytest
import pytest_asyncio
from langchain.schema.messages import AIMessage, HumanMessage, SystemMessage

from src.exceptions import StateValidationError
from src.services.agent_state_manager import AgentStateManager
from src.services.conversation_service import ConversationError, ConversationService


class TestConversationService:
    """Unit tests for ConversationService with LLM summarization"""

    @pytest_asyncio.fixture
    async def mock_state_manager(self):
        """Create mock AgentStateManager"""
        manager = Mock(spec=AgentStateManager)
        manager.get_state = AsyncMock()
        manager.update_state = AsyncMock()
        return manager

    @pytest_asyncio.fixture
    async def mock_llm(self):
        """Create mock LLM for testing"""
        with patch("src.services.conversation_service.create_llm") as mock_create:
            mock_llm = AsyncMock()
            mock_create.return_value = mock_llm
            yield mock_llm

    @pytest_asyncio.fixture
    async def conversation_service(self, mock_state_manager, mock_llm):
        """Create ConversationService instance with mocked dependencies"""
        service = ConversationService(mock_state_manager)
        service.llm = mock_llm
        return service

    @pytest.fixture
    def sample_messages(self):
        """Sample messages for testing"""
        return [
            HumanMessage(content="What are the patient's symptoms?"),
            AIMessage(
                content="The patient presents with chest pain and shortness of breath.",
                metadata={"agent_type": "patient", "phase": "history"},
            ),
            HumanMessage(content="How long has this been going on?"),
            AIMessage(
                content="The symptoms started about 2 hours ago.",
                metadata={"agent_type": "patient", "phase": "history"},
            ),
            AIMessage(
                content="Good question about symptom duration. Consider asking about pain characteristics.",
                metadata={"agent_type": "trainer", "phase": "history"},
            ),
        ]

    @pytest.fixture
    def sample_state(self, sample_messages):
        """Sample state with messages and metadata"""
        return {
            "messages": sample_messages,
            "current_phase": "history",
            "case_data": {
                "specialty": "Cardiology",
                "difficulty": "intermediate",
                "title": "Acute Chest Pain",
            },
        }

    @pytest.mark.asyncio
    async def test_format_conversation_history(
        self, conversation_service: ConversationService, sample_messages
    ):
        """Test formatting conversation history for display"""
        # Act
        formatted = await conversation_service.format_conversation_history(
            sample_messages, include_metadata=False
        )

        # Assert
        assert "Student: What are the patient's symptoms?" in formatted
        assert "Patient: The patient presents with chest pain" in formatted
        assert "Trainer: Good question about symptom duration" in formatted
        assert formatted.count("Student:") == 2
        assert formatted.count("Patient:") == 2
        assert formatted.count("Trainer:") == 1

    @pytest.mark.asyncio
    async def test_add_message_success(
        self,
        conversation_service: ConversationService,
        mock_state_manager,
        sample_state,
    ):
        """Test adding a message to conversation"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = sample_state

        # Act
        result = await conversation_service.add_message(
            session_id=session_id,
            role="student",
            content="Can you describe the pain?",
            phase="history",
        )

        # Assert
        assert result["role"] == "student"
        assert result["content"] == "Can you describe the pain?"
        assert result["message_type"] == "HumanMessage"
        assert "timestamp" in result["metadata"]
        mock_state_manager.update_state.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_message_invalid_role(
        self, conversation_service: ConversationService
    ):
        """Test adding message with invalid role raises error"""
        # Act & Assert
        with pytest.raises(ConversationError) as exc_info:
            await conversation_service.add_message(
                session_id="test-session", role="invalid_role", content="Test message"
            )
        assert "Invalid role" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_add_message_empty_content(
        self, conversation_service: ConversationService
    ):
        """Test adding message with empty content raises error"""
        # Act & Assert
        with pytest.raises(ConversationError) as exc_info:
            await conversation_service.add_message(
                session_id="test-session", role="student", content=""
            )
        assert "content cannot be empty" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_conversation_turns(
        self,
        conversation_service: ConversationService,
        mock_state_manager,
        sample_state,
    ):
        """Test retrieving conversation turns"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = sample_state

        # Act
        turns = await conversation_service.get_conversation_turns(
            session_id=session_id, limit=3
        )

        # Assert
        assert len(turns) == 3
        assert turns[0]["role"] == "student"
        assert turns[1]["role"] == "patient"
        assert turns[2]["role"] == "student"
        assert all("content" in turn for turn in turns)
        assert all("type" in turn for turn in turns)

    @pytest.mark.asyncio
    async def test_summarize_conversation_with_llm(
        self,
        conversation_service: ConversationService,
        mock_state_manager,
        mock_llm,
        sample_state,
    ):
        """Test LLM-based conversation summarization"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = sample_state

        # Mock LLM response
        mock_response = Mock()
        mock_response.content = """
        **Medical Training Session Summary**

        Session Overview: The student is conducting a history-taking session with a patient presenting with acute chest pain.

        Key Medical Findings:
        - Chief complaint: Chest pain and shortness of breath
        - Onset: 2 hours ago
        - Urgency: Potentially emergent cardiac presentation

        Student Performance:
        - Strengths: Asked about symptom duration appropriately
        - Areas for improvement: Should explore pain characteristics in more detail

        Recommendations: Focus on OPQRST assessment for pain characterization.
        """
        mock_llm.ainvoke.return_value = mock_response

        # Act
        summary = await conversation_service.summarize_conversation(session_id)

        # Assert
        assert "Medical Training Session Summary" in summary
        assert "chest pain" in summary.lower()
        assert "Student Performance" in summary
        mock_llm.ainvoke.assert_called_once()

        # Verify the prompt was built correctly
        call_args = mock_llm.ainvoke.call_args
        messages = call_args[0][0]
        assert len(messages) == 2
        assert isinstance(messages[0], SystemMessage)
        assert isinstance(messages[1], HumanMessage)
        assert "Cardiology" in messages[0].content
        assert "intermediate" in messages[0].content

    @pytest.mark.asyncio
    async def test_summarize_conversation_llm_fallback(
        self,
        conversation_service: ConversationService,
        mock_state_manager,
        mock_llm,
        sample_state,
    ):
        """Test fallback to basic summary when LLM fails"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = sample_state

        # Mock LLM failure
        mock_llm.ainvoke.side_effect = Exception("LLM API error")

        # Act
        summary = await conversation_service.summarize_conversation(session_id)

        # Assert
        assert "Fallback Mode" in summary
        assert "Current Phase: history" in summary
        assert "Total Messages: 5" in summary
        assert "Student:" in summary
        assert "Patient:" in summary

    @pytest.mark.asyncio
    async def test_summarize_empty_conversation(
        self, conversation_service: ConversationService, mock_state_manager
    ):
        """Test summarizing empty conversation"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = {"messages": []}

        # Act
        summary = await conversation_service.summarize_conversation(session_id)

        # Assert
        assert summary == "No conversation to summarize."

    @pytest.mark.asyncio
    async def test_clear_conversation(
        self, conversation_service: ConversationService, mock_state_manager
    ):
        """Test clearing conversation history"""
        # Arrange
        session_id = "test-session-123"

        # Act
        await conversation_service.clear_conversation(session_id)

        # Assert
        mock_state_manager.update_state.assert_called_once_with(
            session_id, {"messages": []}
        )

    @pytest.mark.asyncio
    async def test_get_message_count(
        self,
        conversation_service: ConversationService,
        mock_state_manager,
        sample_state,
    ):
        """Test getting message count"""
        # Arrange
        session_id = "test-session-123"
        mock_state_manager.get_state.return_value = sample_state

        # Act
        count = await conversation_service.get_message_count(session_id)

        # Assert
        assert count == 5

    @pytest.mark.asyncio
    async def test_role_mapping_correctness(
        self, conversation_service: ConversationService
    ):
        """Test that role mapping creates correct message types"""
        # Test student -> HumanMessage
        student_msg = conversation_service.ROLE_MAPPING["student"]("Test content")
        assert isinstance(student_msg, HumanMessage)

        # Test patient -> AIMessage with metadata
        patient_msg = conversation_service.ROLE_MAPPING["patient"]("Test content")
        assert isinstance(patient_msg, AIMessage)
        assert patient_msg.metadata.get("agent_type") == "patient"

        # Test trainer -> AIMessage with metadata
        trainer_msg = conversation_service.ROLE_MAPPING["trainer"]("Test content")
        assert isinstance(trainer_msg, AIMessage)
        assert trainer_msg.metadata.get("agent_type") == "trainer"

        # Test system -> SystemMessage
        system_msg = conversation_service.ROLE_MAPPING["system"]("Test content")
        assert isinstance(system_msg, SystemMessage)

    @pytest.mark.asyncio
    async def test_format_conversation_for_llm(
        self, conversation_service: ConversationService, sample_messages
    ):
        """Test internal method for formatting conversation for LLM"""
        # Act
        formatted = await conversation_service._format_conversation_for_llm(
            sample_messages
        )

        # Assert
        lines = formatted.split("\n")
        assert len(lines) == 5
        assert lines[0].startswith("STUDENT:")
        assert lines[1].startswith("PATIENT [Phase: history]:")
        assert lines[2].startswith("STUDENT:")
        assert lines[3].startswith("PATIENT [Phase: history]:")
        assert lines[4].startswith("TRAINER [Phase: history]:")

    def test_build_summary_prompt(self, conversation_service: ConversationService):
        """Test building LLM summarization prompt"""
        # Arrange
        conversation = "STUDENT: Test\nPATIENT: Response"
        case_info = {"specialty": "Cardiology", "difficulty": "advanced"}

        # Act
        prompt = conversation_service._build_summary_prompt(
            conversation=conversation,
            current_phase="examination",
            case_info=case_info,
            total_messages=10,
            analyzed_messages=5,
        )

        # Assert
        assert "Medical Specialty: Cardiology" in prompt
        assert "Difficulty Level: advanced" in prompt
        assert "Current Phase: examination" in prompt
        assert "Total Session Messages: 10" in prompt
        assert "Messages Analyzed: 5" in prompt
        assert "STUDENT: Test" in prompt
        assert "PATIENT: Response" in prompt
        assert "Student Performance Highlights" in prompt
        assert "Key Medical Findings" in prompt
        assert "Recommendations" in prompt

    @pytest.mark.asyncio
    async def test_invalid_session_id_handling(
        self, conversation_service: ConversationService
    ):
        """Test that invalid session IDs are properly handled"""
        # Test empty session ID
        with pytest.raises(StateValidationError) as exc_info:
            await conversation_service.get_conversation_turns("")
        assert "Session ID is required" in str(exc_info.value)

        # Test None session ID
        with pytest.raises(StateValidationError) as exc_info:
            await conversation_service.summarize_conversation(None)
        assert "Session ID is required" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_state_manager_validation(self):
        """Test that invalid state manager is rejected"""
        # Test with None
        with pytest.raises(ConversationError) as exc_info:
            ConversationService(None)
        assert "AgentStateManager is required" in str(exc_info.value)

        # Test with invalid object
        invalid_manager = Mock()
        del invalid_manager.get_state  # Remove required method
        with pytest.raises(ConversationError) as exc_info:
            ConversationService(invalid_manager)
        assert "Invalid AgentStateManager" in str(exc_info.value)
