# ABOUTME: Contract test for POST /sessions endpoint - training session creation
# ABOUTME: Validates session creation schema and workflow initiation for medical training

import uuid

import httpx
import pytest


class TestSessionsCreateContract:
    """
    Contract test for POST /sessions endpoint.
    Tests the API contract for creating new training sessions.

    CRITICAL: This test MUST FAIL until the actual endpoint is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        """Mock authentication headers for testing protected endpoints."""
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    @pytest.fixture
    def valid_session_payload(self) -> dict:
        """Valid session creation payload matching API spec."""
        return {
            "case_id": "550e8400-e29b-41d4-a716-446655440000",
            "session_type": "practice",
        }

    @pytest.fixture
    def invalid_payloads(self) -> list[dict]:
        """Invalid payloads to test validation."""
        return [
            {},  # Empty payload
            {"case_id": "550e8400-e29b-41d4-a716-446655440000"},  # Missing session_type
            {"session_type": "practice"},  # Missing case_id
            {"case_id": "invalid-uuid", "session_type": "practice"},  # Invalid UUID
            {
                "case_id": "550e8400-e29b-41d4-a716-446655440000",
                "session_type": "invalid",
            },  # Invalid session_type
            {"case_id": "", "session_type": ""},  # Empty values
        ]

    def test_sessions_create_endpoint_exists(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that the sessions create endpoint is accessible (will fail until implemented)."""
        response = client.post("/sessions", json={}, headers=auth_headers)

        # Endpoint should exist (not 404) - will fail until implemented
        assert response.status_code != 404, "Sessions create endpoint does not exist"

    def test_sessions_create_success_response_contract(
        self,
        client: httpx.Client,
        valid_session_payload: dict,
        auth_headers: dict[str, str],
    ) -> None:
        """
        Test successful session creation response matches API contract.

        Expected response (HTTP 201):
        {
            "id": "uuid",
            "student_id": "uuid",
            "case_id": "uuid",
            "session_type": "practice|assessment|retry",
            "current_phase": "history|review_systems|physical_exam|differential|lab_orders|assessment|treatment",
            "phase_progress": "object",
            "started_at": "date-time",
            "completed_at": "date-time|null",
            "is_completed": "boolean",
            "final_score": "number|null"
        }
        """
        response = client.post(
            "/sessions", json=valid_session_payload, headers=auth_headers
        )

        # Should return 201 for successful creation
        assert (
            response.status_code == 201
        ), f"Expected 201, got {response.status_code}: {response.text}"

        response_data = response.json()

        # Validate required fields per API contract
        required_fields = [
            "id",
            "student_id",
            "case_id",
            "session_type",
            "current_phase",
            "started_at",
            "is_completed",
        ]
        for field in required_fields:
            assert field in response_data, f"Missing required field: {field}"

        # Validate data types
        assert isinstance(response_data["id"], str), "id must be string (UUID)"
        assert isinstance(
            response_data["student_id"], str
        ), "student_id must be string (UUID)"
        assert isinstance(
            response_data["case_id"], str
        ), "case_id must be string (UUID)"
        assert isinstance(
            response_data["session_type"], str
        ), "session_type must be string"
        assert isinstance(
            response_data["current_phase"], str
        ), "current_phase must be string"
        assert isinstance(response_data["started_at"], str), "started_at must be string"
        assert isinstance(
            response_data["is_completed"], bool
        ), "is_completed must be boolean"

        # Validate UUID formats
        assert len(response_data["id"]) == 36, "id should be UUID format (36 chars)"
        assert response_data["id"].count("-") == 4, "id should contain 4 hyphens (UUID)"
        assert (
            len(response_data["student_id"]) == 36
        ), "student_id should be UUID format"
        assert len(response_data["case_id"]) == 36, "case_id should be UUID format"

        # Validate case_id matches request
        assert (
            response_data["case_id"] == valid_session_payload["case_id"]
        ), "case_id should match request"

        # Validate session_type matches request
        assert (
            response_data["session_type"] == valid_session_payload["session_type"]
        ), "session_type should match request"

        # Validate enum values
        valid_session_types = ["practice", "assessment", "retry"]
        assert (
            response_data["session_type"] in valid_session_types
        ), f"session_type must be one of {valid_session_types}"

        valid_phases = [
            "history",
            "review_systems",
            "physical_exam",
            "differential",
            "lab_orders",
            "assessment",
            "treatment",
        ]
        assert (
            response_data["current_phase"] in valid_phases
        ), f"current_phase must be one of {valid_phases}"

        # Validate initial state
        assert (
            response_data["is_completed"] is False
        ), "New session should not be completed"
        assert (
            response_data["current_phase"] == "history"
        ), "New session should start with history phase"

        # Validate datetime format
        assert (
            "T" in response_data["started_at"]
        ), "started_at should be ISO datetime format"

        # Validate nullable fields
        if "completed_at" in response_data:
            assert (
                response_data["completed_at"] is None
            ), "New session completed_at should be null"

        if "final_score" in response_data:
            assert (
                response_data["final_score"] is None
            ), "New session final_score should be null"

        # Validate phase_progress if present
        if "phase_progress" in response_data:
            assert isinstance(
                response_data["phase_progress"], dict
            ), "phase_progress must be object"

    def test_sessions_create_authentication_required(
        self, client: httpx.Client, valid_session_payload: dict
    ) -> None:
        """Test that authentication is required for session creation."""
        response = client.post("/sessions", json=valid_session_payload)

        # Should return 401 for unauthenticated request
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"

    def test_sessions_create_request_validation(
        self,
        client: httpx.Client,
        invalid_payloads: list[dict],
        auth_headers: dict[str, str],
    ) -> None:
        """Test that invalid session creation requests are properly rejected."""
        for payload in invalid_payloads:
            response = client.post("/sessions", json=payload, headers=auth_headers)

            # Should return 400 or 422 for validation errors
            assert response.status_code in [
                400,
                422,
            ], f"Invalid payload should be rejected: {payload}"

    def test_sessions_create_content_type_validation(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that endpoint only accepts application/json content type."""

        # Test with wrong content type
        response = client.post(
            "/sessions",
            data="case_id=550e8400-e29b-41d4-a716-446655440000&session_type=practice",
            headers={
                **auth_headers,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )

        # Should reject non-JSON content type
        assert response.status_code in [400, 415], "Should reject non-JSON content type"

    def test_sessions_create_case_validation(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test validation of case_id field."""
        invalid_cases = [
            {"case_id": "not-a-uuid", "session_type": "practice"},
            {"case_id": "12345", "session_type": "practice"},
            {"case_id": "", "session_type": "practice"},
            {"case_id": None, "session_type": "practice"},
        ]

        for payload in invalid_cases:
            response = client.post("/sessions", json=payload, headers=auth_headers)

            # Should reject invalid case_id
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid case_id: {payload['case_id']}"

    def test_sessions_create_session_type_validation(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test validation of session_type field."""
        invalid_session_types = [
            "invalid",
            "exam",
            "test",
            "",
            None,
            123,
        ]

        for session_type in invalid_session_types:
            payload = {
                "case_id": "550e8400-e29b-41d4-a716-446655440000",
                "session_type": session_type,
            }
            response = client.post("/sessions", json=payload, headers=auth_headers)

            # Should reject invalid session_type
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid session_type: {session_type}"

    def test_sessions_create_nonexistent_case(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test response for non-existent case_id."""
        non_existent_case = {
            "case_id": str(uuid.uuid4()),  # Valid UUID but non-existent case
            "session_type": "practice",
        }

        response = client.post(
            "/sessions", json=non_existent_case, headers=auth_headers
        )

        # Should return 404 for non-existent case
        assert (
            response.status_code == 404
        ), f"Expected 404 for non-existent case, got {response.status_code}"

    def test_sessions_create_response_headers(
        self,
        client: httpx.Client,
        valid_session_payload: dict,
        auth_headers: dict[str, str],
    ) -> None:
        """Test that response includes proper headers."""
        response = client.post(
            "/sessions", json=valid_session_payload, headers=auth_headers
        )

        if response.status_code == 201:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

            # Should include Location header for created resource
            if "location" in response.headers:
                location = response.headers["location"]
                response_data = response.json()
                assert (
                    response_data["id"] in location
                ), "Location header should contain session ID"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.contract,
    pytest.mark.sessions,
    pytest.mark.training_sessions,
    pytest.mark.tdd,
]


# Test discovery help
def test_contract_test_discoverable():
    """Ensure this contract test is discoverable by test runners."""
    assert True, "Contract test is discoverable"
