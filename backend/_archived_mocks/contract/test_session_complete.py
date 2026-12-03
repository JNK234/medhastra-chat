# ABOUTME: Contract test for POST /sessions/{session_id}/complete endpoint - session completion
# ABOUTME: Validates session completion and performance report generation

import httpx
import pytest


class TestSessionCompleteContract:
    """Contract test for POST /sessions/{session_id}/complete endpoint."""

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

    def test_session_complete_endpoint_exists(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            f"/sessions/{valid_session_id}/complete", headers=auth_headers
        )
        assert response.status_code != 404, "Session complete endpoint does not exist"

    def test_session_complete_success_response_contract(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.post(
            f"/sessions/{valid_session_id}/complete", headers=auth_headers
        )

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()
        required_fields = [
            "id",
            "session_id",
            "student_id",
            "overall_score",
            "generated_at",
        ]
        for field in required_fields:
            assert field in response_data, f"Missing required field: {field}"

    def test_session_complete_authentication_required(
        self, client: httpx.Client, valid_session_id: str
    ) -> None:
        response = client.post(f"/sessions/{valid_session_id}/complete")
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"


pytestmark = [pytest.mark.contract, pytest.mark.completion, pytest.mark.tdd]
