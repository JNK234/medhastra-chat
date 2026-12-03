# ABOUTME: Contract test for GET /sessions/{session_id}/stream endpoint - SSE streaming
# ABOUTME: Validates real-time session updates via Server-Sent Events

import httpx
import pytest


class TestSessionStreamContract:
    """Contract test for GET /sessions/{session_id}/stream endpoint."""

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

    def test_session_stream_endpoint_exists(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.get(
            f"/sessions/{valid_session_id}/stream", headers=auth_headers
        )
        assert response.status_code != 404, "Session stream endpoint does not exist"

    def test_session_stream_success_response_contract(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.get(
            f"/sessions/{valid_session_id}/stream", headers=auth_headers
        )

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        # Should return SSE content type
        if response.status_code == 200:
            content_type = response.headers.get("content-type", "")
            assert "text/event-stream" in content_type, "Should return SSE content type"

    def test_session_stream_authentication_required(
        self, client: httpx.Client, valid_session_id: str
    ) -> None:
        response = client.get(f"/sessions/{valid_session_id}/stream")
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"


pytestmark = [pytest.mark.contract, pytest.mark.streaming, pytest.mark.tdd]
