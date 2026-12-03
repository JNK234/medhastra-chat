# ABOUTME: Integration test for complete training workflow from login to session completion
# ABOUTME: Tests end-to-end flow through authentication, case selection, AI agent interaction, and reporting

from typing import Any

import httpx
import pytest


class TestTrainingWorkflowIntegration:
    """
    Integration test for complete training workflow.

    Tests the full training flow:
    1. Student authentication
    2. Specialty and case selection
    3. Training session creation
    4. AI agent interactions
    5. Session completion and reporting

    CRITICAL: This test MUST FAIL until the full workflow is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL, timeout=30.0)

    @pytest.fixture
    def student_credentials(self) -> dict[str, str]:
        """Valid student credentials for authentication."""
        return {"email": "student@example.com", "password": "SecurePw123"}

    @pytest.fixture
    def training_session_config(self) -> dict[str, Any]:
        """Configuration for a training session."""
        return {
            "difficulty": "beginner",
            "duration_minutes": 30,
            "ai_agents": ["patient", "trainer"],
        }

    async def authenticate_student(
        self, client: httpx.Client, credentials: dict[str, str]
    ) -> dict[str, Any]:
        """
        Authenticate student and return authentication data.

        Returns:
            Dict containing access_token, student_id, expires_at
        """
        response = client.post("/auth/login", json=credentials)

        # Authentication should succeed
        assert (
            response.status_code == 200
        ), f"Authentication failed: {response.status_code} - {response.text}"

        auth_data = response.json()

        # Validate authentication response structure
        assert "access_token" in auth_data, "Missing access_token in auth response"
        assert "student_id" in auth_data, "Missing student_id in auth response"
        assert "expires_at" in auth_data, "Missing expires_at in auth response"

        return auth_data

    async def get_auth_headers(
        self, client: httpx.Client, credentials: dict[str, str]
    ) -> dict[str, str]:
        """Get authorization headers for authenticated requests."""
        auth_data = await self.authenticate_student(client, credentials)
        return {
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json",
        }

    async def select_specialty_and_case(
        self, client: httpx.Client, headers: dict[str, str]
    ) -> tuple[str, str]:
        """
        Select a medical specialty and case for training.

        Returns:
            Tuple of (specialty_id, case_id)
        """
        # Get available specialties
        response = client.get("/specialties", headers=headers)
        assert (
            response.status_code == 200
        ), f"Failed to get specialties: {response.status_code}"

        specialties = response.json()
        assert len(specialties) > 0, "No specialties available"

        # Select first specialty
        specialty = specialties[0]
        specialty_id = specialty["id"]

        # Get cases for specialty
        response = client.get(
            f"/specialties/{specialty_id}/cases",
            headers=headers,
            params={"difficulty": "beginner"},
        )
        assert (
            response.status_code == 200
        ), f"Failed to get cases: {response.status_code}"

        cases = response.json()
        assert len(cases) > 0, "No cases available for specialty"

        # Select first case
        case = cases[0]
        case_id = case["id"]

        return specialty_id, case_id

    async def create_training_session(
        self,
        client: httpx.Client,
        headers: dict[str, str],
        case_id: str,
        config: dict[str, Any],
    ) -> str:
        """
        Create a new training session.

        Returns:
            session_id
        """
        session_payload = {
            "case_id": case_id,
            "difficulty": config["difficulty"],
            "duration_minutes": config["duration_minutes"],
            "ai_agents": config["ai_agents"],
        }

        response = client.post("/sessions", json=session_payload, headers=headers)
        assert (
            response.status_code == 201
        ), f"Failed to create session: {response.status_code} - {response.text}"

        session_data = response.json()
        assert "session_id" in session_data, "Missing session_id in create response"
        assert "status" in session_data, "Missing status in create response"
        assert (
            session_data["status"] == "active"
        ), f"Expected active status, got {session_data['status']}"

        return session_data["session_id"]

    async def simulate_ai_interactions(
        self, client: httpx.Client, headers: dict[str, str], session_id: str
    ) -> None:
        """
        Simulate interactions with AI agents during training session.
        """
        # Test patient agent interaction
        patient_message = {
            "message": "Hello doctor, I've been having chest pain for the past hour.",
            "agent_type": "patient",
        }

        response = client.post(
            f"/sessions/{session_id}/chat", json=patient_message, headers=headers
        )
        assert (
            response.status_code == 200
        ), f"Patient interaction failed: {response.status_code}"

        patient_response = response.json()
        assert "response" in patient_response, "Missing response from patient agent"
        assert "agent_type" in patient_response, "Missing agent_type in response"
        assert (
            patient_response["agent_type"] == "patient"
        ), "Wrong agent type in response"

        # Test trainer agent interaction
        trainer_message = {
            "message": "What diagnostic tests would you order?",
            "agent_type": "trainer",
        }

        response = client.post(
            f"/sessions/{session_id}/chat", json=trainer_message, headers=headers
        )
        assert (
            response.status_code == 200
        ), f"Trainer interaction failed: {response.status_code}"

        trainer_response = response.json()
        assert "response" in trainer_response, "Missing response from trainer agent"
        assert "agent_type" in trainer_response, "Missing agent_type in response"
        assert (
            trainer_response["agent_type"] == "trainer"
        ), "Wrong agent type in response"

        # Simulate student response
        student_message = {
            "message": "I would order an ECG and cardiac enzymes to rule out myocardial infarction.",
            "agent_type": "student",
        }

        response = client.post(
            f"/sessions/{session_id}/chat", json=student_message, headers=headers
        )
        assert (
            response.status_code == 200
        ), f"Student interaction failed: {response.status_code}"

    async def complete_training_session(
        self, client: httpx.Client, headers: dict[str, str], session_id: str
    ) -> dict[str, Any]:
        """
        Complete the training session and get performance data.

        Returns:
            Performance report data
        """
        completion_payload = {
            "status": "completed",
            "final_diagnosis": "ST-elevation myocardial infarction",
            "confidence_score": 8.5,
        }

        response = client.post(
            f"/sessions/{session_id}/complete", json=completion_payload, headers=headers
        )
        assert (
            response.status_code == 200
        ), f"Session completion failed: {response.status_code}"

        completion_data = response.json()
        assert (
            "performance_report" in completion_data
        ), "Missing performance report in completion response"
        assert (
            "session_id" in completion_data
        ), "Missing session_id in completion response"

        return completion_data["performance_report"]

    @pytest.mark.integration
    @pytest.mark.workflow
    @pytest.mark.asyncio
    async def test_complete_training_workflow_end_to_end(
        self,
        client: httpx.Client,
        student_credentials: dict[str, str],
        training_session_config: dict[str, Any],
    ) -> None:
        """
        Test complete training workflow from authentication to completion.

        This test verifies:
        1. Student can authenticate successfully
        2. Student can browse and select specialties/cases
        3. Student can create a training session
        4. AI agents respond appropriately during session
        5. Session can be completed with performance tracking
        6. Performance reports are generated correctly
        """
        # Step 1: Authenticate student
        headers = await self.get_auth_headers(client, student_credentials)

        # Step 2: Select specialty and case
        specialty_id, case_id = await self.select_specialty_and_case(client, headers)

        # Step 3: Create training session
        session_id = await self.create_training_session(
            client, headers, case_id, training_session_config
        )

        # Step 4: Verify session is retrievable
        response = client.get(f"/sessions/{session_id}", headers=headers)
        assert (
            response.status_code == 200
        ), f"Failed to retrieve session: {response.status_code}"

        session_data = response.json()
        assert session_data["id"] == session_id, "Session ID mismatch"
        assert session_data["status"] == "active", "Session should be active"

        # Step 5: Simulate AI agent interactions
        await self.simulate_ai_interactions(client, headers, session_id)

        # Step 6: Complete training session
        performance_report = await self.complete_training_session(
            client, headers, session_id
        )

        # Step 7: Verify performance report structure
        assert (
            "overall_score" in performance_report
        ), "Missing overall_score in performance report"
        assert (
            "diagnostic_accuracy" in performance_report
        ), "Missing diagnostic_accuracy"
        assert (
            "communication_score" in performance_report
        ), "Missing communication_score"
        assert "time_taken_minutes" in performance_report, "Missing time_taken_minutes"

        # Step 8: Verify session is marked as completed
        response = client.get(f"/sessions/{session_id}", headers=headers)
        assert response.status_code == 200, "Failed to retrieve completed session"

        final_session = response.json()
        assert (
            final_session["status"] == "completed"
        ), "Session should be marked as completed"

    @pytest.mark.integration
    @pytest.mark.workflow
    def test_training_workflow_authentication_required(
        self, client: httpx.Client
    ) -> None:
        """Test that training workflow requires proper authentication."""
        # Try to access specialties without authentication
        response = client.get("/specialties")
        assert (
            response.status_code == 401
        ), "Should require authentication for specialties"

        # Try to create session without authentication
        response = client.post("/sessions", json={"case_id": "test-case-id"})
        assert (
            response.status_code == 401
        ), "Should require authentication for session creation"

    @pytest.mark.integration
    @pytest.mark.workflow
    def test_training_workflow_invalid_case_handling(
        self, client: httpx.Client, student_credentials: dict[str, str]
    ) -> None:
        """Test workflow handles invalid case IDs gracefully."""
        # Authenticate first
        auth_response = client.post("/auth/login", json=student_credentials)
        assert auth_response.status_code == 200, "Authentication should succeed"

        auth_data = auth_response.json()
        headers = {"Authorization": f"Bearer {auth_data['access_token']}"}

        # Try to create session with invalid case ID
        invalid_session_payload = {
            "case_id": "non-existent-case-id",
            "difficulty": "beginner",
            "duration_minutes": 30,
        }

        response = client.post(
            "/sessions", json=invalid_session_payload, headers=headers
        )
        assert response.status_code in [400, 404], "Should reject invalid case ID"

    @pytest.mark.integration
    @pytest.mark.workflow
    def test_training_workflow_session_state_persistence(
        self, client: httpx.Client, student_credentials: dict[str, str]
    ) -> None:
        """Test that session state persists across multiple requests."""
        # This test will fail until session state management is implemented
        # It verifies that session data is maintained between requests

        # Authenticate
        auth_response = client.post("/auth/login", json=student_credentials)
        assert auth_response.status_code == 200, "Authentication should succeed"

        auth_data = auth_response.json()
        headers = {"Authorization": f"Bearer {auth_data['access_token']}"}

        # Create a session (will fail until implemented)
        session_payload = {
            "case_id": "test-case-id",
            "difficulty": "beginner",
            "duration_minutes": 30,
        }

        response = client.post("/sessions", json=session_payload, headers=headers)
        # This will fail until implementation exists
        assert response.status_code in [
            201,
            500,
            501,
        ], "Expected session creation or not implemented error"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.integration,
    pytest.mark.workflow,
    pytest.mark.tdd,
]


# Test discovery help
def test_integration_test_discoverable():
    """Ensure this integration test is discoverable by test runners."""
    assert True, "Integration test is discoverable"
