# ABOUTME: Comprehensive unit tests for AgentIntegrationService - implements test analysis specifications
# ABOUTME: Tests message processing, agent initialization, and error handling for AI agent workflow integration

"""
Test module for AgentIntegrationService core business logic

Implements test specifications from: test_analysis_backend_api_20250911_140000.md

This module tests:
- Agent initialization with session validation
- Student message processing through LangGraph agents
- Error handling for agent execution failures
- State management and response aggregation
"""

import pytest
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from src.agents.state_schema import MedicalCaseData
from src.database.connection import AuthenticatedUser
from src.services.agent_integration import AgentIntegrationService
from src.services.agent_orchestrator import AgentExecutionError, SessionNotFoundError


@pytest.mark.unit
@pytest.mark.agent
class TestAgentIntegrationService:
    """Test suite implementing AgentIntegrationService unit test specifications from analysis report."""

    @pytest.fixture
    def agent_service(self):
        """AgentIntegrationService instance for testing."""
        return AgentIntegrationService()

    @pytest.fixture
    def mock_session_data(self, sample_session_data):
        """Mock session data for agent testing."""
        return {
            **sample_session_data,
            "metadata": {"thread_id": None}
        }

    @pytest.fixture
    def mock_initialized_session_data(self, sample_session_data):
        """Mock session data with initialized thread_id."""
        return {
            **sample_session_data,
            "metadata": {"thread_id": "thread_123"}
        }

    @pytest.fixture
    def mock_authenticated_user_service(self, mock_authenticated_user):
        """Mock authenticated user for service testing."""
        return mock_authenticated_user

    @pytest.mark.asyncio
    async def test_initialize_agents_success(self, agent_service, mock_session_data, 
                                           sample_case_data, mock_authenticated_user_service):
        """
        Test successful agent initialization for a training session.
        
        Implements: AgentIntegrationService initialize_agents success scenario from analysis report
        Given: Valid session_id with existing session and case data
        When: initialize_agents is called
        Then: Agents are initialized and thread_id is stored in session metadata
        """
        # Arrange
        session_id = mock_session_data["id"]
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service, '_get_user_context') as mock_get_user, \
             patch.object(agent_service, '_get_case_data') as mock_get_case, \
             patch.object(agent_service, '_update_session_metadata') as mock_update_metadata, \
             patch.object(agent_service.orchestrator, 'create_training_session') as mock_create_session:
            
            # Setup mocks
            mock_get_session.return_value = mock_session_data
            mock_get_user.return_value = mock_authenticated_user_service
            mock_get_case.return_value = sample_case_data
            mock_create_session.return_value = {"thread_id": "new_thread_123"}
            mock_update_metadata.return_value = None
            
            # Act
            result = await agent_service.initialize_agents(session_id)
            
            # Assert
            assert result is True
            
            # Verify method calls
            mock_get_session.assert_called_once_with(session_id)
            mock_get_user.assert_called_once_with(mock_session_data["student_id"])
            mock_get_case.assert_called_once_with(mock_session_data["case_id"])
            mock_create_session.assert_called_once()
            mock_update_metadata.assert_called_once_with(session_id, {"thread_id": "new_thread_123"})
            
            # Verify AgentOrchestrator was called with correct parameters
            call_args = mock_create_session.call_args[1]
            assert call_args["user"] == mock_authenticated_user_service
            assert call_args["student_id"] == mock_session_data["student_id"]
            assert isinstance(call_args["case_data"], MedicalCaseData)

    @pytest.mark.asyncio
    async def test_initialize_agents_already_initialized(self, agent_service, mock_initialized_session_data):
        """
        Test agent initialization when session is already initialized.
        
        Implements: AgentIntegrationService idempotency from analysis report
        Given: Session with existing thread_id
        When: initialize_agents is called
        Then: Returns True without reinitializing
        """
        # Arrange
        session_id = mock_initialized_session_data["id"]
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session:
            mock_get_session.return_value = mock_initialized_session_data
            
            # Act
            result = await agent_service.initialize_agents(session_id)
            
            # Assert
            assert result is True
            mock_get_session.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_initialize_agents_session_not_found(self, agent_service):
        """
        Test agent initialization fails when session doesn't exist.
        
        Implements: AgentIntegrationService session validation from analysis report
        Given: Non-existent session_id
        When: initialize_agents is called
        Then: SessionNotFoundError is raised
        """
        # Arrange
        session_id = "nonexistent_session"
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session:
            mock_get_session.return_value = None
            
            # Act & Assert
            with pytest.raises(SessionNotFoundError) as exc_info:
                await agent_service.initialize_agents(session_id)
            
            assert session_id in str(exc_info.value)
            mock_get_session.assert_called_once_with(session_id)

    @pytest.mark.asyncio
    async def test_initialize_agents_case_not_found(self, agent_service, mock_session_data, 
                                                   mock_authenticated_user_service):
        """
        Test agent initialization fails when case doesn't exist.
        
        Implements: AgentIntegrationService case validation from analysis report
        Given: Valid session but non-existent case
        When: initialize_agents is called
        Then: AgentExecutionError is raised
        """
        # Arrange
        session_id = mock_session_data["id"]
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service, '_get_user_context') as mock_get_user, \
             patch.object(agent_service, '_get_case_data') as mock_get_case:
            
            mock_get_session.return_value = mock_session_data
            mock_get_user.return_value = mock_authenticated_user_service
            mock_get_case.return_value = None  # Case not found
            
            # Act & Assert
            with pytest.raises(AgentExecutionError) as exc_info:
                await agent_service.initialize_agents(session_id)
            
            assert "Case" in str(exc_info.value)
            assert "not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_initialize_agents_orchestrator_failure(self, agent_service, mock_session_data,
                                                         sample_case_data, mock_authenticated_user_service):
        """
        Test agent initialization handles orchestrator failures.
        
        Implements: AgentIntegrationService error handling from analysis report
        Given: Valid inputs but orchestrator create_training_session fails
        When: initialize_agents is called
        Then: AgentExecutionError is raised
        """
        # Arrange
        session_id = mock_session_data["id"]
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service, '_get_user_context') as mock_get_user, \
             patch.object(agent_service, '_get_case_data') as mock_get_case, \
             patch.object(agent_service.orchestrator, 'create_training_session') as mock_create_session:
            
            mock_get_session.return_value = mock_session_data
            mock_get_user.return_value = mock_authenticated_user_service
            mock_get_case.return_value = sample_case_data
            mock_create_session.side_effect = Exception("Agent orchestration failed")
            
            # Act & Assert
            with pytest.raises(AgentExecutionError) as exc_info:
                await agent_service.initialize_agents(session_id)
            
            assert "Agent initialization failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_process_student_message_success(self, agent_service, mock_session_data,
                                                  mock_authenticated_user_service):
        """
        Test successful student message processing through agents.
        
        Implements: AgentIntegrationService process_student_message success scenario from analysis report
        Given: Valid session_id and student message
        When: process_student_message is called
        Then: Agent responses are returned with proper structure
        """
        # Arrange
        session_id = mock_session_data["id"]
        message = "What symptoms should I ask about for chest pain?"
        
        # Mock agent responses generator
        async def mock_agent_generator():
            yield {'type': 'agent_response', 'agent': 'trainer', 'content': 'Start with onset and character of pain'}
            yield {'type': 'agent_response', 'agent': 'patient', 'content': 'My chest pain started 2 hours ago'}
            yield {'type': 'phase_update', 'new_phase': 'history_collection'}
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service.orchestrator, 'stream_agent_interaction') as mock_stream:
            
            mock_get_session.return_value = mock_session_data
            mock_stream.return_value = mock_agent_generator()
            
            # Act
            result = await agent_service.process_student_message(session_id, message)
            
            # Assert
            assert 'agent_responses' in result
            assert len(result['agent_responses']) == 2  # Two agent responses
            
            trainer_response = next(r for r in result['agent_responses'] if r['agent'] == 'trainer')
            patient_response = next(r for r in result['agent_responses'] if r['agent'] == 'patient')
            
            assert trainer_response['content'] == 'Start with onset and character of pain'
            assert patient_response['content'] == 'My chest pain started 2 hours ago'
            
            assert 'state_updates' in result
            assert 'phase_info' in result
            
            # Verify orchestrator was called correctly
            mock_stream.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_student_message_session_not_found(self, agent_service):
        """
        Test message processing fails when session doesn't exist.
        
        Implements: AgentIntegrationService session validation from analysis report
        Given: Non-existent session_id
        When: process_student_message is called
        Then: SessionNotFoundError is raised
        """
        # Arrange
        session_id = "nonexistent_session"
        message = "Test message"
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session:
            mock_get_session.return_value = None
            
            # Act & Assert
            with pytest.raises(SessionNotFoundError) as exc_info:
                await agent_service.process_student_message(session_id, message)
            
            assert session_id in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_process_student_message_agent_timeout(self, agent_service, mock_session_data):
        """
        Test message processing handles agent execution timeouts.
        
        Implements: AgentIntegrationService timeout handling from analysis report
        Given: Valid inputs but agent processing times out
        When: process_student_message is called
        Then: AgentExecutionError is raised with timeout information
        """
        # Arrange
        session_id = mock_session_data["id"]
        message = "Complex differential diagnosis question"
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service.orchestrator, 'stream_agent_interaction') as mock_stream:
            
            mock_get_session.return_value = mock_session_data
            mock_stream.side_effect = AgentExecutionError("Agent processing timeout")
            
            # Act & Assert
            with pytest.raises(AgentExecutionError) as exc_info:
                await agent_service.process_student_message(session_id, message)
            
            assert "timeout" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_process_student_message_invalid_format(self, agent_service, mock_session_data):
        """
        Test message processing handles invalid message formats.
        
        Implements: AgentIntegrationService input validation from analysis report
        Given: Valid session but invalid/empty message
        When: process_student_message is called
        Then: Appropriate validation error is raised
        """
        # Arrange
        session_id = mock_session_data["id"]
        invalid_messages = [None, "", "   ", "a" * 10000]  # None, empty, whitespace, too long
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session:
            mock_get_session.return_value = mock_session_data
            
            for invalid_message in invalid_messages:
                # Act & Assert
                with pytest.raises((ValueError, AgentExecutionError)) as exc_info:
                    await agent_service.process_student_message(session_id, invalid_message)
                
                # Verify error message indicates validation failure
                error_msg = str(exc_info.value).lower()
                assert any(word in error_msg for word in ['invalid', 'empty', 'message'])

    @pytest.mark.asyncio
    async def test_process_student_message_state_persistence(self, agent_service, mock_session_data):
        """
        Test that message processing updates session state correctly.
        
        Implements: AgentIntegrationService state management from analysis report
        Given: Valid message processing with state changes
        When: process_student_message is called
        Then: State updates are properly persisted and returned
        """
        # Arrange
        session_id = mock_session_data["id"]
        message = "I want to examine the patient"
        
        # Mock agent responses with state changes
        async def mock_agent_generator():
            yield {'type': 'agent_response', 'agent': 'patient', 'content': 'Please proceed with examination'}
            yield {'type': 'state_update', 'key': 'current_action', 'value': 'physical_examination'}
            yield {'type': 'phase_update', 'new_phase': 'physical_examination'}
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service.orchestrator, 'stream_agent_interaction') as mock_stream, \
             patch.object(agent_service, '_update_session_state') as mock_update_state:
            
            mock_get_session.return_value = mock_session_data
            mock_stream.return_value = mock_agent_generator()
            mock_update_state.return_value = None
            
            # Act
            result = await agent_service.process_student_message(session_id, message)
            
            # Assert
            assert 'state_updates' in result
            assert result['state_updates']['current_action'] == 'physical_examination'
            
            assert 'phase_info' in result
            assert result['phase_info']['new_phase'] == 'physical_examination'
            
            # Verify state was persisted
            mock_update_state.assert_called()

    @pytest.mark.asyncio
    async def test_process_student_message_conversation_history(self, agent_service, mock_session_data):
        """
        Test that conversation history is maintained during message processing.
        
        Implements: AgentIntegrationService conversation persistence from analysis report
        Given: Multiple messages in a session
        When: process_student_message is called repeatedly
        Then: Conversation history is maintained and accessible
        """
        # Arrange
        session_id = mock_session_data["id"]
        messages = [
            "Hello, I'm here to take your history",
            "Can you tell me about your chest pain?",
            "When did it start?"
        ]
        
        conversation_history = []
        
        async def mock_agent_generator(message):
            # Simulate agent responses that reference history
            if len(conversation_history) == 0:
                yield {'type': 'agent_response', 'agent': 'patient', 'content': 'Hello doctor'}
            elif "history" in message:
                yield {'type': 'agent_response', 'agent': 'patient', 'content': 'Sure, I can tell you about my symptoms'}
            else:
                yield {'type': 'agent_response', 'agent': 'patient', 'content': 'The pain started 2 hours ago'}
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service.orchestrator, 'stream_agent_interaction') as mock_stream, \
             patch.object(agent_service, '_get_conversation_history') as mock_get_history, \
             patch.object(agent_service, '_save_conversation_turn') as mock_save_turn:
            
            mock_get_session.return_value = mock_session_data
            mock_get_history.return_value = conversation_history
            mock_save_turn.side_effect = lambda *args: conversation_history.append(args)
            
            for message in messages:
                mock_stream.return_value = mock_agent_generator(message)
                
                # Act
                result = await agent_service.process_student_message(session_id, message)
                
                # Assert conversation is growing
                assert len(conversation_history) > 0
                mock_save_turn.assert_called()
                
            # Verify final conversation length
            assert len(conversation_history) == len(messages)

    @pytest.mark.asyncio
    async def test_process_student_message_concurrent_sessions(self, agent_service):
        """
        Test message processing handles concurrent session isolation.
        
        Implements: AgentIntegrationService concurrency safety from analysis report
        Given: Multiple concurrent sessions processing messages
        When: process_student_message is called for different sessions
        Then: Sessions are properly isolated and don't interfere
        """
        # Arrange
        session_ids = [str(uuid4()), str(uuid4())]
        messages = ["Session 1 message", "Session 2 message"]
        
        async def mock_agent_generator(session_id, message):
            # Simulate session-specific responses
            yield {'type': 'agent_response', 'agent': 'patient', 'content': f'Response for {session_id}: {message}'}
        
        with patch.object(agent_service, '_get_session_data') as mock_get_session, \
             patch.object(agent_service.orchestrator, 'stream_agent_interaction') as mock_stream:
            
            # Mock session data for both sessions
            def mock_session_lookup(session_id):
                return {
                    "id": session_id,
                    "student_id": str(uuid4()),
                    "case_id": str(uuid4()),
                    "current_phase": "history_collection"
                }
            
            mock_get_session.side_effect = mock_session_lookup
            mock_stream.side_effect = lambda **kwargs: mock_agent_generator(
                kwargs.get('session_id', 'unknown'), 
                kwargs.get('message', 'unknown')
            )
            
            # Act - Process messages concurrently
            import asyncio
            tasks = [
                agent_service.process_student_message(session_ids[0], messages[0]),
                agent_service.process_student_message(session_ids[1], messages[1])
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Assert both sessions processed successfully
            assert len(results) == 2
            for i, result in enumerate(results):
                assert not isinstance(result, Exception)
                assert 'agent_responses' in result
                # Verify session-specific response content
                response_content = result['agent_responses'][0]['content']
                assert session_ids[i] in response_content
                assert messages[i] in response_content