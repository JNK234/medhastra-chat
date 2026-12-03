# ABOUTME: Contract test for GET /students/{student_id}/profile endpoint
# ABOUTME: Validates student profile API schema and authentication requirements for medical training

import uuid

import httpx
import pytest


class TestStudentProfileContract:
    """
    Contract test for GET /students/{student_id}/profile endpoint.
    Tests the API contract defined in api-spec.yaml without requiring implementation.

    CRITICAL: This test MUST FAIL until the actual endpoint is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_student_id(self) -> str:
        """Valid UUID for student ID testing."""
        return "550e8400-e29b-41d4-a716-446655440000"

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        """Mock authentication headers for testing protected endpoints."""
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    @pytest.fixture
    def invalid_student_ids(self) -> list[str]:
        """Invalid student IDs for validation testing."""
        return [
            "not-a-uuid",
            "12345",
            "",
            "550e8400-e29b-41d4-a716",  # Incomplete UUID
            "550e8400-e29b-41d4-a716-446655440000-extra",  # Too long
        ]

    def test_student_profile_endpoint_exists(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that the student profile endpoint is accessible (will fail until implemented)."""
        response = client.get(
            f"/students/{valid_student_id}/profile", headers=auth_headers
        )

        # Endpoint should exist (not 404) - will fail until implemented
        assert (
            response.status_code != 404
        ), f"Student profile endpoint does not exist for ID: {valid_student_id}"

    def test_student_profile_success_response_contract(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        """
        Test successful student profile response matches API contract.

        Expected response (HTTP 200):
        {
            "id": "uuid",
            "email": "string (email format)",
            "name": "string",
            "specialty_preferences": ["string"],
            "current_level": "beginner|intermediate|advanced",
            "created_at": "date-time"
        }
        """
        response = client.get(
            f"/students/{valid_student_id}/profile", headers=auth_headers
        )

        # Should return 200 for valid student ID with auth
        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()

        # Validate required fields per API contract
        required_fields = [
            "id",
            "email",
            "name",
            "specialty_preferences",
            "current_level",
        ]
        for field in required_fields:
            assert field in response_data, f"Missing required field: {field}"

        # Validate data types
        assert isinstance(response_data["id"], str), "id must be string (UUID)"
        assert isinstance(response_data["email"], str), "email must be string"
        assert isinstance(response_data["name"], str), "name must be string"
        assert isinstance(
            response_data["specialty_preferences"], list
        ), "specialty_preferences must be array"
        assert isinstance(
            response_data["current_level"], str
        ), "current_level must be string"

        # Validate UUID format for student ID
        assert len(response_data["id"]) == 36, "id should be UUID format (36 chars)"
        assert response_data["id"].count("-") == 4, "id should contain 4 hyphens (UUID)"

        # Validate email format (basic check)
        email = response_data["email"]
        assert "@" in email and "." in email, f"email should be valid format: {email}"

        # Validate current_level enum values
        valid_levels = ["beginner", "intermediate", "advanced"]
        assert (
            response_data["current_level"] in valid_levels
        ), f"current_level must be one of {valid_levels}"

        # Validate specialty_preferences array contains strings
        for preference in response_data["specialty_preferences"]:
            assert isinstance(
                preference, str
            ), "All specialty_preferences must be strings"

        # Validate created_at if present (optional field)
        if "created_at" in response_data:
            assert isinstance(
                response_data["created_at"], str
            ), "created_at must be string"
            assert (
                "T" in response_data["created_at"]
            ), "created_at should be ISO datetime format"

    def test_student_profile_authentication_required(
        self, client: httpx.Client, valid_student_id: str
    ) -> None:
        """Test that authentication is required for student profile endpoint."""
        # Request without auth headers
        response = client.get(f"/students/{valid_student_id}/profile")

        # Should return 401 for unauthenticated request
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"

    def test_student_profile_invalid_auth_token(
        self, client: httpx.Client, valid_student_id: str
    ) -> None:
        """Test response for invalid authentication token."""
        invalid_auth_headers = {"Authorization": "Bearer invalid_token_123"}

        response = client.get(
            f"/students/{valid_student_id}/profile", headers=invalid_auth_headers
        )

        # Should return 401 for invalid token
        assert (
            response.status_code == 401
        ), f"Expected 401 for invalid token, got {response.status_code}"

    def test_student_profile_invalid_uuid_format(
        self,
        client: httpx.Client,
        invalid_student_ids: list[str],
        auth_headers: dict[str, str],
    ) -> None:
        """Test that invalid UUID formats are rejected."""
        for invalid_id in invalid_student_ids:
            response = client.get(
                f"/students/{invalid_id}/profile", headers=auth_headers
            )

            # Should return 400 for invalid UUID format
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid UUID: {invalid_id}"

    def test_student_profile_not_found(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test response for non-existent student ID."""
        # Valid UUID format but non-existent student
        non_existent_id = str(uuid.uuid4())

        response = client.get(
            f"/students/{non_existent_id}/profile", headers=auth_headers
        )

        # Should return 404 for non-existent student
        assert (
            response.status_code == 404
        ), f"Expected 404 for non-existent student, got {response.status_code}"

    def test_student_profile_response_headers(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that response includes proper headers."""
        response = client.get(
            f"/students/{valid_student_id}/profile", headers=auth_headers
        )

        if response.status_code == 200:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

    def test_student_profile_authorization_levels(
        self, client: httpx.Client, valid_student_id: str
    ) -> None:
        """Test different authorization scenarios."""
        # Test different auth header formats
        auth_scenarios = [
            {"Authorization": ""},  # Empty auth
            {"Authorization": "Basic dGVzdDp0ZXN0"},  # Wrong auth type
            {"Authorization": "Bearer"},  # Missing token
            {},  # No auth header
        ]

        for headers in auth_scenarios:
            response = client.get(
                f"/students/{valid_student_id}/profile", headers=headers
            )

            # All should return 401 for insufficient auth
            assert (
                response.status_code == 401
            ), f"Should reject insufficient auth: {headers}"

    def test_student_profile_path_parameter_validation(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test path parameter validation for student_id."""
        # Test with special characters and edge cases
        edge_case_ids = [
            "../admin",  # Path traversal attempt
            "null",  # String null
            "undefined",  # String undefined
            "%20",  # URL encoded space
        ]

        for edge_id in edge_case_ids:
            response = client.get(f"/students/{edge_id}/profile", headers=auth_headers)

            # Should reject all edge cases with 400 or 404
            assert response.status_code in [
                400,
                404,
                422,
            ], f"Should reject edge case ID: {edge_id}"

    def test_student_profile_response_data_consistency(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        """Test that response data is consistent across multiple requests."""
        responses = []

        # Make multiple requests
        for _ in range(3):
            response = client.get(
                f"/students/{valid_student_id}/profile", headers=auth_headers
            )
            if response.status_code == 200:
                responses.append(response.json())

        # If we got successful responses, they should be consistent
        if len(responses) > 1:
            first_response = responses[0]
            for subsequent_response in responses[1:]:
                assert (
                    first_response == subsequent_response
                ), "Student profile responses should be consistent"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.contract,
    pytest.mark.student,
    pytest.mark.auth,
    pytest.mark.tdd,
]


# Test discovery help
def test_contract_test_discoverable():
    """Ensure this contract test is discoverable by test runners."""
    assert True, "Contract test is discoverable"
