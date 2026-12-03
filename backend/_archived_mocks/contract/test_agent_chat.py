# ABOUTME: Contract test for POST /sessions/{session_id}/chat endpoint - AI agent interactions
# ABOUTME: Validates chat messaging schema and AI agent response format

import httpx
import pytest


class TestAgentChatContract:
    """Contract test for POST /sessions/{session_id}/chat endpoint."""

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_session_id(self) -> str:
        return "550e8400-e29b-41d4-a716-446655440000"

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    @pytest.fixture
    def valid_chat_payload(self) -> dict:
        return {
            "message": "What is the patient's chief complaint?",
            "agent_type": "patient",
            "current_phase": "history",
        }

    def test_agent_chat_endpoint_exists(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            f"/sessions/{valid_session_id}/chat", json={}, headers=auth_headers
        )
        assert response.status_code != 404, "Agent chat endpoint does not exist"

    def test_agent_chat_success_response_contract(
        self,
        client: httpx.Client,
        valid_session_id: str,
        valid_chat_payload: dict,
        auth_headers: dict[str, str],
    ) -> None:
        response = client.post(
            f"/sessions/{valid_session_id}/chat",
            json=valid_chat_payload,
            headers=auth_headers,
        )

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()
        required_fields = [
            "response",
            "agent_type",
            "feedback_type",
            "phase_advancement",
            "timestamp",
        ]
        for field in required_fields:
            assert field in response_data, f"Missing required field: {field}"

    def test_agent_chat_authentication_required(
        self, client: httpx.Client, valid_session_id: str, valid_chat_payload: dict
    ) -> None:
        response = client.post(
            f"/sessions/{valid_session_id}/chat", json=valid_chat_payload
        )
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"


pytestmark = [pytest.mark.contract, pytest.mark.agents, pytest.mark.tdd]
