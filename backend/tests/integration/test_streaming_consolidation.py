# ABOUTME: T056 SSE streaming endpoint consolidation tests with real Supabase integration
# ABOUTME: Tests endpoint deduplication, real agent orchestrator integration, and SSE functionality

import asyncio
import json
import os
import pathlib
from datetime import datetime
from typing import Any, AsyncGenerator
from uuid import UUID, uuid4

import httpx
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from src.main import app

# Load environment from root directory
root_env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


@pytest.mark.integration
@pytest.mark.streaming
@pytest.mark.asyncio
class TestStreamingConsolidationT056:
    """
    Comprehensive failing tests for T056 SSE endpoint consolidation.
    
    These tests validate:
    1. Endpoint routing consolidation (sessions → streaming)
    2. Duplicate endpoint removal verification  
    3. Real agent orchestrator integration
    4. SSE connection lifecycle management
    5. Authentication and error handling
    
    Tests will initially FAIL until T056 consolidation is implemented.
    """

    @pytest.fixture(autouse=True)
    def setup_class(self):
        """Setup test environment and validate configuration"""
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")
        self.supabase_service_key = os.getenv("SUPABASE_SERVICE_KEY")
        self.base_url = "http://localhost:8000"
        
        # Validate required environment variables
        assert self.supabase_url, "SUPABASE_URL environment variable required"
        assert self.supabase_anon_key, "SUPABASE_ANON_KEY environment variable required"
        assert self.supabase_service_key, "SUPABASE_SERVICE_KEY environment variable required"

        # Use verified test credentials from existing integration tests
        self.test_email = "test.student@example.com"
        self.test_password = "fake-pw-01"
        self.test_name = "Test User"
        
        self.access_token = None
        self.user_id = None
        self.test_session_id = None

    async def authenticate_user(self) -> tuple[str, UUID]:
        """Authenticate test user and return access token and user ID"""
        if self.access_token and self.user_id:
            return self.access_token, self.user_id
            
        async with httpx.AsyncClient() as client:
            # Login with verified test credentials
            response = await client.post(
                f"{self.base_url}/api/v1/auth/login",
                json={
                    "email": self.test_email,
                    "password": self.test_password
                }
            )
            assert response.status_code == 200, f"Login failed: {response.text}"
            
            auth_data = response.json()
            self.access_token = auth_data["access_token"]
            self.user_id = UUID(auth_data["user_id"])
            
            return self.access_token, self.user_id

    async def create_test_session(self) -> UUID:
        """Create a test training session for streaming tests"""
        if self.test_session_id:
            return self.test_session_id
            
        access_token, user_id = await self.authenticate_user()
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/v1/sessions",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "specialty_id": "general_medicine",
                    "case_type": "diagnosis",
                    "difficulty": "intermediate"
                }
            )
            assert response.status_code == 201, f"Session creation failed: {response.text}"
            
            session_data = response.json()
            self.test_session_id = UUID(session_data["id"])
            
            return self.test_session_id

    # =============================================================================
    # T056 CONSOLIDATION TESTS - These will FAIL until consolidation is complete
    # =============================================================================

    async def test_01_consolidated_endpoint_routing(self):
        """
        Test that consolidated endpoint routes correctly after T056.
        
        EXPECTED BEHAVIOR AFTER T056:
        - /api/v1/stream/sessions/{session_id}/sse should work
        - Should connect to real agent_orchestrator.stream_agent_interaction()
        - Should return proper SSE EventSourceResponse
        
        This test will FAIL initially because:
        - Routing consolidation not yet implemented
        - Real agent orchestrator integration not connected
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test the consolidated streaming endpoint
            response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream",
                    "Cache-Control": "no-cache"
                },
                timeout=10.0
            )
            
            # After T056: Should return 200 with SSE headers
            assert response.status_code == 200, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"Consolidated endpoint failed with {response.status_code}: {response.text}"
            )
            
            # Verify SSE content type
            assert response.headers.get("content-type") == "text/event-stream", (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Missing SSE content-type header"
            )
            
            # Verify connection established event
            sse_data = response.text
            assert "event: connected" in sse_data, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Missing connection establishment event"
            )

    async def test_02_duplicate_endpoint_removal(self):
        """
        Test that duplicate sessions endpoint is removed after T056.
        
        EXPECTED BEHAVIOR AFTER T056:
        - /api/v1/sessions/{session_id}/stream should return 404 (removed)
        - Only consolidated /api/v1/stream/sessions/{session_id}/sse should work
        
        This test will FAIL initially because:
        - Duplicate endpoint still exists in sessions.py:1173
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test that old duplicate endpoint is removed
            response = await client.get(
                f"{self.base_url}/api/v1/sessions/{session_id}/stream",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                },
                timeout=5.0
            )
            
            # After T056: Should return 404 (endpoint removed)
            assert response.status_code == 404, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"Duplicate endpoint still exists, returned {response.status_code} instead of 404"
            )

    async def test_03_real_agent_orchestrator_integration(self):
        """
        Test real agent orchestrator integration after T056.
        
        EXPECTED BEHAVIOR AFTER T056:
        - Streaming should connect to agent_orchestrator.stream_agent_interaction()
        - Should process real agent workflows (not mocks)
        - Should return actual agent response events
        
        This test will FAIL initially because:
        - Real agent orchestrator integration not implemented
        - Currently uses agent_integration_service instead
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        # First send a message to trigger agent processing
        async with httpx.AsyncClient() as client:
            message_response = await client.post(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/message",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "content": "Hello, I need help with a patient diagnosis.",
                    "message_type": "student_message"
                }
            )
            
            # Should succeed in triggering agent interaction
            assert message_response.status_code in [200, 201], (
                f"Message sending failed: {message_response.text}"
            )
            
            # Now test SSE stream for agent responses
            sse_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                },
                timeout=15.0
            )
            
            assert sse_response.status_code == 200, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"SSE endpoint failed: {sse_response.text}"
            )
            
            # Parse SSE stream for agent response events
            sse_content = sse_response.text
            
            # Should contain actual agent response events (not just pings)
            assert "event: agent_response" in sse_content or "event: message" in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "No agent response events found - real orchestrator integration missing"
            )
            
            # Should contain actual medical content (indicates real agent processing)
            assert any(keyword in sse_content.lower() for keyword in [
                "patient", "diagnosis", "symptom", "treatment", "medical"
            ]), (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "No medical content found - real agent orchestrator not connected"
            )

    async def test_04_sse_connection_lifecycle(self):
        """
        Test SSE connection lifecycle management after T056.
        
        EXPECTED BEHAVIOR AFTER T056:
        - Connection establishment with proper events
        - Heartbeat/ping events for keep-alive
        - Graceful disconnect handling
        - Proper error event format
        
        This test will FAIL initially because:
        - Complete lifecycle management not implemented
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                }
            )
            
            assert response.status_code == 200, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"SSE connection failed: {response.text}"
            )
            
            sse_content = response.text
            
            # Verify connection lifecycle events
            assert "event: connected" in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Missing connection establishment event"
            )
            
            # Should contain session_id in connection data
            assert str(session_id) in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Missing session_id in connection event"
            )
            
            # Should contain timestamp for tracking
            assert "timestamp" in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Missing timestamp in events"
            )

    async def test_05_authentication_and_authorization(self):
        """
        Test authentication and authorization in consolidated endpoint.
        
        EXPECTED BEHAVIOR AFTER T056:
        - Proper JWT validation with HTTPBearer
        - User access control for sessions
        - Appropriate error responses for auth failures
        
        This test will FAIL initially because:
        - Complete authentication flow not implemented
        """
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test without authentication
            unauth_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={"Accept": "text/event-stream"}
            )
            
            assert unauth_response.status_code == 401, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"Unauthenticated request should return 401, got {unauth_response.status_code}"
            )
            
            # Test with invalid token
            invalid_response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": "Bearer invalid_token",
                    "Accept": "text/event-stream"
                }
            )
            
            assert invalid_response.status_code == 401, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"Invalid token should return 401, got {invalid_response.status_code}"
            )

    async def test_06_session_access_control(self):
        """
        Test session access control in consolidated endpoint.
        
        EXPECTED BEHAVIOR AFTER T056:
        - Users can only access their own sessions
        - Proper 403 for unauthorized session access
        - Session existence validation
        
        This test will FAIL initially because:
        - Complete access control not implemented
        """
        access_token, user_id = await self.authenticate_user()
        
        # Test with non-existent session
        fake_session_id = uuid4()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{fake_session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                }
            )
            
            assert response.status_code == 404, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"Non-existent session should return 404, got {response.status_code}"
            )

    async def test_07_error_handling_and_recovery(self):
        """
        Test error handling and recovery in consolidated endpoint.
        
        EXPECTED BEHAVIOR AFTER T056:
        - Proper error event format in SSE stream
        - Graceful handling of agent failures
        - Recovery from temporary issues
        
        This test will FAIL initially because:
        - Complete error handling not implemented
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test SSE stream error handling
            response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                },
                timeout=10.0
            )
            
            assert response.status_code == 200, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"SSE connection failed: {response.text}"
            )
            
            # SSE stream should handle errors gracefully
            # This validates the error event structure is proper
            sse_content = response.text
            
            # Should not contain unhandled exceptions
            assert "Traceback" not in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Unhandled exceptions in SSE stream"
            )
            
            # Should contain proper event structure
            assert "data:" in sse_content, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                "Invalid SSE event format"
            )

    # =============================================================================
    # IMPLEMENTATION VALIDATION TESTS - For post-T056 verification
    # =============================================================================

    async def test_08_streaming_performance(self):
        """
        Test streaming performance after T056 implementation.
        
        This test validates that the consolidated endpoint performs well
        and can handle concurrent connections efficiently.
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        # Test response time for connection establishment
        start_time = datetime.now()
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "text/event-stream"
                },
                timeout=5.0
            )
            
            connection_time = (datetime.now() - start_time).total_seconds()
            
            assert response.status_code == 200, (
                "T056 CONSOLIDATION NOT COMPLETE: "
                f"SSE connection failed: {response.text}"
            )
            
            # Connection should be established quickly (< 2 seconds)
            assert connection_time < 2.0, (
                "T056 PERFORMANCE ISSUE: "
                f"SSE connection took {connection_time}s, should be < 2s"
            )

    async def test_09_concurrent_connections(self):
        """
        Test concurrent SSE connections after T056.
        
        Validates that multiple clients can connect simultaneously
        without interference.
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        # Test multiple concurrent connections
        async def create_connection() -> int:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/api/v1/stream/sessions/{session_id}/sse",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "text/event-stream"
                    },
                    timeout=5.0
                )
                return response.status_code
        
        # Try 3 concurrent connections
        tasks = [create_connection() for _ in range(3)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # All connections should succeed
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                pytest.fail(
                    f"T056 CONSOLIDATION NOT COMPLETE: "
                    f"Concurrent connection {i} failed: {result}"
                )
            assert result == 200, (
                f"T056 CONSOLIDATION NOT COMPLETE: "
                f"Concurrent connection {i} failed with status {result}"
            )

    # =============================================================================
    # REGRESSION TESTS - Ensure existing functionality still works
    # =============================================================================

    async def test_10_existing_session_endpoints_unchanged(self):
        """
        Test that existing session endpoints remain functional after T056.
        
        Ensures that consolidation doesn't break other session functionality.
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test session details endpoint still works
            response = await client.get(
                f"{self.base_url}/api/v1/sessions/{session_id}",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            assert response.status_code == 200, (
                "T056 REGRESSION: "
                f"Session details endpoint broken: {response.text}"
            )
            
            session_data = response.json()
            assert session_data["id"] == str(session_id), (
                "T056 REGRESSION: "
                "Session data integrity compromised"
            )

    async def test_11_agent_integration_backwards_compatibility(self):
        """
        Test that agent integration maintains backwards compatibility after T056.
        
        Ensures existing agent workflows continue to function.
        """
        access_token, user_id = await self.authenticate_user()
        session_id = await self.create_test_session()
        
        async with httpx.AsyncClient() as client:
            # Test regular message sending still works
            response = await client.post(
                f"{self.base_url}/api/v1/sessions/{session_id}/messages",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "content": "Test message for backwards compatibility",
                    "message_type": "student_message"
                }
            )
            
            # Should still work with existing message endpoints
            assert response.status_code in [200, 201], (
                "T056 REGRESSION: "
                f"Message sending broken: {response.text}"
            )


# =============================================================================
# TEST EXECUTION GUIDANCE
# =============================================================================

"""
T056 STREAMING CONSOLIDATION TEST EXECUTION GUIDE

BEFORE T056 IMPLEMENTATION:
==========================
Run: pytest backend/tests/integration/test_streaming_consolidation.py -v

EXPECTED FAILURES:
- test_01_consolidated_endpoint_routing: 404 (endpoint not implemented)
- test_02_duplicate_endpoint_removal: 200 (duplicate still exists)  
- test_03_real_agent_orchestrator_integration: Missing agent responses
- test_04_sse_connection_lifecycle: Incomplete lifecycle events
- test_05_authentication_and_authorization: Auth flow incomplete
- test_06_session_access_control: Access control not implemented
- test_07_error_handling_and_recovery: Error handling incomplete

AFTER T056 IMPLEMENTATION:
=========================
All tests should PASS, validating:
✅ Single consolidated SSE endpoint at /api/v1/stream/sessions/{id}/sse
✅ Duplicate sessions endpoint removed
✅ Real agent_orchestrator.stream_agent_interaction() connected
✅ Complete SSE lifecycle management
✅ Proper authentication and authorization
✅ Robust error handling and recovery
✅ Performance and concurrency requirements met
✅ No regressions in existing functionality

IMPLEMENTATION CHECKLIST:
========================
□ Remove duplicate endpoint from sessions.py:1173
□ Connect streaming.py to agent_orchestrator.stream_agent_interaction()
□ Implement complete SSE lifecycle management
□ Add proper authentication flow with HTTPBearer
□ Implement session access control validation
□ Add comprehensive error handling with proper SSE events
□ Test performance and concurrency requirements
□ Verify no regressions in existing session endpoints

ENVIRONMENT REQUIREMENTS:
========================
- SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_KEY environment variables
- Test user: test.student@example.com with password: fake-pw-01
- FastAPI application running on localhost:8000
- Real Supabase instance accessible (no mocks)
"""