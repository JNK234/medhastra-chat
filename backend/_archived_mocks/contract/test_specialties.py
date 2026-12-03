# ABOUTME: Contract test for GET /specialties endpoint - medical specialties listing
# ABOUTME: Validates medical specialty schema and data structure for training tool

import httpx
import pytest


class TestSpecialtiesContract:
    """
    Contract test for GET /specialties endpoint.
    Tests the API contract for listing medical specialties.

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

    def test_specialties_endpoint_exists(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that the specialties endpoint is accessible (will fail until implemented)."""
        response = client.get("/specialties", headers=auth_headers)

        # Endpoint should exist (not 404) - will fail until implemented
        assert response.status_code != 404, "Specialties endpoint does not exist"

    def test_specialties_success_response_contract(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """
        Test successful specialties response matches API contract.

        Expected response (HTTP 200):
        [
            {
                "id": "uuid",
                "name": "string",
                "description": "string",
                "case_count": "integer",
                "difficulty_distribution": "object",
                "is_active": "boolean"
            }
        ]
        """
        response = client.get("/specialties", headers=auth_headers)

        # Should return 200 for authenticated request
        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()

        # Should return array of specialties
        assert isinstance(
            response_data, list
        ), "Response should be an array of specialties"

        # Validate each specialty in the response
        for specialty in response_data:
            self._validate_specialty_schema(specialty)

    def test_specialties_authentication_required(self, client: httpx.Client) -> None:
        """Test that authentication is required for specialties endpoint."""
        response = client.get("/specialties")

        # Should return 401 for unauthenticated request
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"

    def test_specialties_invalid_auth_token(self, client: httpx.Client) -> None:
        """Test response for invalid authentication token."""
        invalid_auth_headers = {"Authorization": "Bearer invalid_token_123"}

        response = client.get("/specialties", headers=invalid_auth_headers)

        # Should return 401 for invalid token
        assert (
            response.status_code == 401
        ), f"Expected 401 for invalid token, got {response.status_code}"

    def test_specialties_response_headers(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that response includes proper headers."""
        response = client.get("/specialties", headers=auth_headers)

        if response.status_code == 200:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

    def test_specialties_empty_response_valid(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that empty array is valid response when no specialties exist."""
        response = client.get("/specialties", headers=auth_headers)

        if response.status_code == 200:
            response_data = response.json()
            # Empty array is valid
            if len(response_data) == 0:
                assert isinstance(
                    response_data, list
                ), "Empty response should still be array"

    def test_specialties_data_consistency(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that specialty data is consistent across multiple requests."""
        responses = []

        # Make multiple requests
        for _ in range(3):
            response = client.get("/specialties", headers=auth_headers)
            if response.status_code == 200:
                responses.append(response.json())

        # If we got successful responses, they should be consistent
        if len(responses) > 1:
            first_response = responses[0]
            for subsequent_response in responses[1:]:
                assert (
                    first_response == subsequent_response
                ), "Specialties responses should be consistent"

    def test_specialties_only_active_returned(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test that only active specialties are returned by default."""
        response = client.get("/specialties", headers=auth_headers)

        if response.status_code == 200:
            response_data = response.json()

            # All returned specialties should be active
            for specialty in response_data:
                if "is_active" in specialty:
                    assert (
                        specialty["is_active"] is True
                    ), f"Inactive specialty returned: {specialty['name']}"

    def _validate_specialty_schema(self, specialty: dict) -> None:
        """Validate individual specialty object matches schema."""
        # Required fields per API contract
        required_fields = ["id", "name", "description", "case_count", "is_active"]
        for field in required_fields:
            assert field in specialty, f"Missing required field: {field}"

        # Validate data types
        assert isinstance(specialty["id"], str), "id must be string (UUID)"
        assert isinstance(specialty["name"], str), "name must be string"
        assert isinstance(specialty["description"], str), "description must be string"
        assert isinstance(specialty["case_count"], int), "case_count must be integer"
        assert isinstance(specialty["is_active"], bool), "is_active must be boolean"

        # Validate UUID format for ID
        assert len(specialty["id"]) == 36, "id should be UUID format (36 chars)"
        assert specialty["id"].count("-") == 4, "id should contain 4 hyphens (UUID)"

        # Validate case_count is non-negative
        assert specialty["case_count"] >= 0, "case_count must be non-negative"

        # Validate name is not empty
        assert specialty["name"].strip() != "", "name cannot be empty"

        # Validate difficulty_distribution if present (optional field)
        if "difficulty_distribution" in specialty:
            assert isinstance(
                specialty["difficulty_distribution"], dict
            ), "difficulty_distribution must be object"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.contract,
    pytest.mark.specialties,
    pytest.mark.medical_content,
    pytest.mark.tdd,
]


# Test discovery help
def test_contract_test_discoverable():
    """Ensure this contract test is discoverable by test runners."""
    assert True, "Contract test is discoverable"
