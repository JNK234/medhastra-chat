# ABOUTME: Contract test for GET /sessions/{session_id} endpoint - training session retrieval
# ABOUTME: Validates session data schema and state tracking for medical training sessions

import uuid

import httpx
import pytest


class TestSessionsGetContract:
    """
    Contract test for GET /sessions/{session_id} endpoint.
    Tests the API contract for retrieving training session details.

    CRITICAL: This test MUST FAIL until the actual endpoint is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_session_id(self) -> str:
        """Valid UUID for session ID testing."""
        return "550e8400-e29b-41d4-a716-446655440000"

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        """Mock authentication headers for testing protected endpoints."""
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    @pytest.fixture
    def invalid_session_ids(self) -> list[str]:
        """Invalid session IDs for validation testing."""
        return [
            "not-a-uuid",
            "12345",
            "",
            "550e8400-e29b-41d4-a716",  # Incomplete UUID
            "550e8400-e29b-41d4-a716-446655440000-extra",  # Too long
        ]

    def test_sessions_get_endpoint_exists(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that the sessions get endpoint is accessible (will fail until implemented)."""
        response = client.get(f"/sessions/{valid_session_id}", headers=auth_headers)

        # Endpoint should exist (not 404) - will fail until implemented
        assert (
            response.status_code != 404
        ), f"Sessions get endpoint does not exist for ID: {valid_session_id}"

    def test_sessions_get_success_response_contract(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        """
        Test successful session retrieval response matches API contract.

        Expected response (HTTP 200):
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
        response = client.get(f"/sessions/{valid_session_id}", headers=auth_headers)

        # Should return 200 for valid session ID with auth
        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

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

        # Validate ID matches requested session
        assert (
            response_data["id"] == valid_session_id
        ), f"Response ID {response_data['id']} doesn't match requested {valid_session_id}"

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

        # Validate datetime format
        assert (
            "T" in response_data["started_at"]
        ), "started_at should be ISO datetime format"

        # Validate optional/nullable fields
        if (
            "completed_at" in response_data
            and response_data["completed_at"] is not None
        ):
            assert isinstance(
                response_data["completed_at"], str
            ), "completed_at must be string when present"
            assert (
                "T" in response_data["completed_at"]
            ), "completed_at should be ISO datetime format"

            # If completed_at is set, session should be completed
            if response_data["completed_at"]:
                assert (
                    response_data["is_completed"] is True
                ), "Session with completed_at should be marked as completed"

        if "final_score" in response_data and response_data["final_score"] is not None:
            assert isinstance(
                response_data["final_score"], int | float
            ), "final_score must be number when present"
            assert (
                0 <= response_data["final_score"] <= 100
            ), "final_score should be between 0 and 100"

        # Validate phase_progress if present
        if "phase_progress" in response_data:
            assert isinstance(
                response_data["phase_progress"], dict
            ), "phase_progress must be object"

    def test_sessions_get_authentication_required(
        self, client: httpx.Client, valid_session_id: str
    ) -> None:
        """Test that authentication is required for session retrieval."""
        response = client.get(f"/sessions/{valid_session_id}")

        # Should return 401 for unauthenticated request
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"

    def test_sessions_get_invalid_uuid_format(
        self,
        client: httpx.Client,
        invalid_session_ids: list[str],
        auth_headers: dict[str, str],
    ) -> None:
        """Test that invalid UUID formats are rejected."""
        for invalid_id in invalid_session_ids:
            response = client.get(f"/sessions/{invalid_id}", headers=auth_headers)

            # Should return 400 for invalid UUID format
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid UUID: {invalid_id}"

    def test_sessions_get_not_found(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test response for non-existent session ID."""
        non_existent_id = str(uuid.uuid4())

        response = client.get(f"/sessions/{non_existent_id}", headers=auth_headers)

        # Should return 404 for non-existent session
        assert (
            response.status_code == 404
        ), f"Expected 404 for non-existent session, got {response.status_code}"

    def test_sessions_get_authorization_ownership(
        self, client: httpx.Client, valid_session_id: str
    ) -> None:
        """Test that users can only access their own sessions."""
        different_user_headers = {"Authorization": "Bearer different_user_token"}

        response = client.get(
            f"/sessions/{valid_session_id}", headers=different_user_headers
        )

        # Should return 403 for session belonging to different user, or 401 for invalid token
        assert response.status_code in [
            401,
            403,
        ], f"Should restrict access to user's own sessions, got {response.status_code}"

    def test_sessions_get_response_headers(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that response includes proper headers."""
        response = client.get(f"/sessions/{valid_session_id}", headers=auth_headers)

        if response.status_code == 200:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

    def test_sessions_get_data_consistency(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that session data is consistent across multiple requests."""
        responses = []

        # Make multiple requests
        for _ in range(3):
            response = client.get(f"/sessions/{valid_session_id}", headers=auth_headers)
            if response.status_code == 200:
                responses.append(response.json())

        # If we got successful responses, core data should be consistent
        # Note: current_phase might change, but id, student_id, case_id should remain the same
        if len(responses) > 1:
            first_response = responses[0]
            for subsequent_response in responses[1:]:
                # Immutable fields should be consistent
                immutable_fields = [
                    "id",
                    "student_id",
                    "case_id",
                    "session_type",
                    "started_at",
                ]
                for field in immutable_fields:
                    if field in first_response and field in subsequent_response:
                        assert (
                            first_response[field] == subsequent_response[field]
                        ), f"Field {field} should be consistent"

    def test_sessions_get_session_state_validation(
        self, client: httpx.Client, valid_session_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that session state is logically consistent."""
        response = client.get(f"/sessions/{valid_session_id}", headers=auth_headers)

        if response.status_code == 200:
            response_data = response.json()

            # Logical consistency checks
            if response_data["is_completed"]:
                # Completed sessions should have completion data
                if "completed_at" in response_data:
                    assert (
                        response_data["completed_at"] is not None
                    ), "Completed session should have completed_at"

                if "final_score" in response_data:
                    assert (
                        response_data["final_score"] is not None
                    ), "Completed session should have final_score"

                # Completed sessions should be in final phase
                assert (
                    response_data["current_phase"] == "treatment"
                ), "Completed sessions should be in treatment phase"

            else:
                # Incomplete sessions should not have completion data
                if "completed_at" in response_data:
                    assert (
                        response_data["completed_at"] is None
                    ), "Incomplete session should not have completed_at"

                if "final_score" in response_data:
                    assert (
                        response_data["final_score"] is None
                    ), "Incomplete session should not have final_score"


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
