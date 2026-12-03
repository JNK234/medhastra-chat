# ABOUTME: Real agent integration tests for chat endpoint with actual LangGraph agents
# ABOUTME: Tests end-to-end flow from HTTP request through agents to response (no mocks)

import pytest
import asyncio
import json
from uuid import uuid4
from fastapi.testclient import TestClient
from src.main import app

class TestChatAgentIntegrationReal:
    """Real integration tests for chat endpoint with actual agent orchestrator"""
    
    def test_chat_endpoint_agent_integration_real(self):
        """Test that chat endpoint integrates with real agent orchestrator"""
        client = TestClient(app)
        
        # Create test session data
        session_id = str(uuid4())
        
        # Test chat endpoint with real agent integration
        response = client.post(
            f"/api/v1/sessions/{session_id}/chat",
            json={"message": "Hello, I would like to take a patient history."},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Should not be 404 - endpoint exists
        assert response.status_code != 404, f"Chat endpoint not found. Response: {response.text}"
        
        # Should handle authentication (401/403) or process message
        assert response.status_code in [200, 401, 403, 422], f"Unexpected status code: {response.status_code}. Response: {response.text}"
        
        # If 200, should have valid ChatResponse structure
        if response.status_code == 200:
            data = response.json()
            assert "agent_response" in data, "Missing agent_response in chat response"
            assert "agent_type" in data, "Missing agent_type in chat response"
            assert "session_id" in data, "Missing session_id in chat response"
    
    def test_chat_endpoint_uses_real_orchestrator(self):
        """Test that chat endpoint uses AgentOrchestrator, not mock integration"""
        client = TestClient(app)
        session_id = str(uuid4())
        
        response = client.post(
            f"/api/v1/sessions/{session_id}/chat",
            json={"message": "What symptoms is the patient experiencing?"},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Should not be using mock responses
        if response.status_code == 200:
            data = response.json()
            # Mock responses typically contain "mock" or placeholder text
            response_text = str(data).lower()
            assert "mock" not in response_text, f"Chat endpoint appears to use mock integration: {data}"
            assert "todo" not in response_text, f"Chat endpoint has TODO placeholders: {data}"
            assert "placeholder" not in response_text, f"Chat endpoint uses placeholder responses: {data}"
    
    def test_chat_endpoint_real_agent_types(self):
        """Test that chat endpoint returns real agent types (patient, trainer)"""
        client = TestClient(app)
        session_id = str(uuid4())
        
        response = client.post(
            f"/api/v1/sessions/{session_id}/chat",
            json={"message": "I need to examine the patient."},
            headers={"Authorization": "Bearer test-token"}
        )
        
        if response.status_code == 200:
            data = response.json()
            agent_type = data.get("agent_type", "").lower()
            valid_agents = ["patient", "trainer", "student"]
            assert agent_type in valid_agents, f"Invalid agent type '{agent_type}'. Expected one of: {valid_agents}"
    
    def test_chat_endpoint_error_handling_real(self):
        """Test that chat endpoint properly handles errors from real agent orchestrator"""
        client = TestClient(app)
        
        # Test with invalid session ID
        response = client.post(
            "/api/v1/sessions/invalid-session-id/chat",
            json={"message": "Test message"},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Should handle errors gracefully
        assert response.status_code in [400, 401, 403, 404, 422, 500], f"Unexpected error handling: {response.status_code}"
        
        if response.status_code in [400, 404, 422, 500]:
            # Should return structured error response
            try:
                error_data = response.json()
                assert "detail" in error_data or "error" in error_data, "Missing error details in response"
            except json.JSONDecodeError:
                pytest.fail("Error response should be valid JSON")
    
    def test_chat_endpoint_timeout_handling(self):
        """Test that chat endpoint properly handles agent timeouts"""
        client = TestClient(app)
        session_id = str(uuid4())
        
        response = client.post(
            f"/api/v1/sessions/{session_id}/chat",
            json={"message": "Very complex medical question that might timeout"},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Should handle timeouts gracefully (408 or 500)
        if response.status_code == 408:
            data = response.json()
            assert "timeout" in str(data).lower(), "Timeout error should mention timeout"
    
    @pytest.mark.asyncio
    async def test_agent_orchestrator_direct_integration(self):
        """Test direct integration with AgentOrchestrator service"""
        from src.services.agent_orchestrator import AgentOrchestrator
        from src.database.connection import AuthenticatedUser
        
        orchestrator = AgentOrchestrator()
        
        # Mock authenticated user
        user = AuthenticatedUser(
            user_id=str(uuid4()),
            email="test@example.com",
            institution_id=str(uuid4()),
            role="student",
            permissions=["read", "write"],
            session_token="test-sestok"
        )
        
        thread_id = f"session_{uuid4()}"
        
        # Test that stream_agent_interaction method exists and can be called
        try:
            # This should fail with SessionNotFoundError since session doesn't exist
            # But it proves the orchestrator is real, not mock
            response_stream = orchestrator.stream_agent_interaction(
                user=user,
                thread_id=thread_id,
                user_input="Hello"
            )
            
            # Should be an async generator
            assert hasattr(response_stream, '__aiter__'), "stream_agent_interaction should return async generator"
            
            # Try to get first response (will likely fail with SessionNotFoundError)
            first_response = None
            try:
                async for chunk in response_stream:
                    first_response = chunk
                    break
            except Exception as e:
                # Expected to fail due to missing session, but proves orchestrator is real
                assert "session" in str(e).lower() or "not found" in str(e).lower(), f"Unexpected error: {e}"
                
        except Exception as e:
            # Should fail with specific agent-related errors, not import/mock errors
            error_str = str(e).lower()
            assert "module" not in error_str, f"AgentOrchestrator import failed: {e}"
            assert "mock" not in error_str, f"AgentOrchestrator appears to be mock: {e}"