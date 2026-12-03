# ABOUTME: Contract test for GET /specialties/{specialty_id}/cases endpoint
# ABOUTME: Validates medical case schema and filtering for specialty-specific training cases

import uuid

import httpx
import pytest


class TestSpecialtyCasesContract:
    """
    Contract test for GET /specialties/{specialty_id}/cases endpoint.
    Tests the API contract for retrieving cases by medical specialty.

    CRITICAL: This test MUST FAIL until the actual endpoint is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_specialty_id(self) -> str:
        """Valid UUID for specialty ID testing."""
        return "550e8400-e29b-41d4-a716-446655440000"

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        """Mock authentication headers for testing protected endpoints."""
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    @pytest.fixture
    def invalid_specialty_ids(self) -> list[str]:
        """Invalid specialty IDs for validation testing."""
        return [
            "not-a-uuid",
            "12345",
            "",
            "550e8400-e29b-41d4-a716",  # Incomplete UUID
            "550e8400-e29b-41d4-a716-446655440000-extra",  # Too long
        ]

    def test_specialty_cases_endpoint_exists(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test that the specialty cases endpoint is accessible (will fail until implemented)."""
        response = client.get(
            f"/specialties/{valid_specialty_id}/cases", headers=auth_headers
        )

        # Endpoint should exist (not 404) - will fail until implemented
        assert (
            response.status_code != 404
        ), f"Specialty cases endpoint does not exist for ID: {valid_specialty_id}"

    def test_specialty_cases_success_response_contract(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """
        Test successful specialty cases response matches API contract.

        Expected response (HTTP 200):
        [
            {
                "id": "uuid",
                "title": "string",
                "specialty_id": "uuid",
                "difficulty_level": "beginner|intermediate|advanced",
                "patient_background": "object",
                "presenting_symptoms": ["string"],
                "learning_objectives": ["string"],
                "is_active": "boolean",
                "created_at": "date-time"
            }
        ]
        """
        response = client.get(
            f"/specialties/{valid_specialty_id}/cases", headers=auth_headers
        )

        # Should return 200 for valid specialty ID with auth
        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()

        # Should return array of cases
        assert isinstance(
            response_data, list
        ), "Response should be an array of medical cases"

        # Validate each case in the response
        for case in response_data:
            self._validate_medical_case_schema(case, valid_specialty_id)

    def test_specialty_cases_authentication_required(
        self, client: httpx.Client, valid_specialty_id: str
    ) -> None:
        """Test that authentication is required for specialty cases endpoint."""
        response = client.get(f"/specialties/{valid_specialty_id}/cases")

        # Should return 401 for unauthenticated request
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"

    def test_specialty_cases_invalid_uuid_format(
        self,
        client: httpx.Client,
        invalid_specialty_ids: list[str],
        auth_headers: dict[str, str],
    ) -> None:
        """Test that invalid UUID formats are rejected."""
        for invalid_id in invalid_specialty_ids:
            response = client.get(
                f"/specialties/{invalid_id}/cases", headers=auth_headers
            )

            # Should return 400 for invalid UUID format
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid UUID: {invalid_id}"

    def test_specialty_cases_not_found(
        self, client: httpx.Client, auth_headers: dict[str, str]
    ) -> None:
        """Test response for non-existent specialty ID."""
        non_existent_id = str(uuid.uuid4())

        response = client.get(
            f"/specialties/{non_existent_id}/cases", headers=auth_headers
        )

        # Should return 404 for non-existent specialty
        assert (
            response.status_code == 404
        ), f"Expected 404 for non-existent specialty, got {response.status_code}"

    def test_specialty_cases_query_parameters(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test query parameter filtering functionality."""
        query_params = [
            {"difficulty": "beginner"},
            {"difficulty": "intermediate"},
            {"difficulty": "advanced"},
            {"limit": "5"},
            {"limit": "10"},
            {"difficulty": "beginner", "limit": "3"},
        ]

        for params in query_params:
            response = client.get(
                f"/specialties/{valid_specialty_id}/cases",
                headers=auth_headers,
                params=params,
            )

            if response.status_code == 200:
                response_data = response.json()

                # Validate limit parameter
                if "limit" in params:
                    expected_limit = int(params["limit"])
                    assert (
                        len(response_data) <= expected_limit
                    ), f"Response exceeds limit: {len(response_data)} > {expected_limit}"

                # Validate difficulty filter
                if "difficulty" in params:
                    expected_difficulty = params["difficulty"]
                    for case in response_data:
                        if "difficulty_level" in case:
                            assert (
                                case["difficulty_level"] == expected_difficulty
                            ), f"Case has wrong difficulty: {case['difficulty_level']} != {expected_difficulty}"

    def test_specialty_cases_invalid_query_parameters(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test handling of invalid query parameters."""
        invalid_params = [
            {"difficulty": "expert"},  # Invalid difficulty level
            {"difficulty": ""},  # Empty difficulty
            {"limit": "0"},  # Zero limit
            {"limit": "-1"},  # Negative limit
            {"limit": "abc"},  # Non-numeric limit
            {"limit": "1000"},  # Excessive limit
        ]

        for params in invalid_params:
            response = client.get(
                f"/specialties/{valid_specialty_id}/cases",
                headers=auth_headers,
                params=params,
            )

            # Should return 400 for invalid query parameters
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid params: {params}"

    def test_specialty_cases_default_limit(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test that default limit is applied when not specified."""
        response = client.get(
            f"/specialties/{valid_specialty_id}/cases", headers=auth_headers
        )

        if response.status_code == 200:
            response_data = response.json()

            # Should respect default limit of 10 per API spec
            assert (
                len(response_data) <= 10
            ), f"Default limit exceeded: {len(response_data)} > 10"

    def test_specialty_cases_response_headers(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test that response includes proper headers."""
        response = client.get(
            f"/specialties/{valid_specialty_id}/cases", headers=auth_headers
        )

        if response.status_code == 200:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

    def test_specialty_cases_empty_response_valid(
        self,
        client: httpx.Client,
        valid_specialty_id: str,
        auth_headers: dict[str, str],
    ) -> None:
        """Test that empty array is valid response when no cases exist for specialty."""
        response = client.get(
            f"/specialties/{valid_specialty_id}/cases", headers=auth_headers
        )

        if response.status_code == 200:
            response_data = response.json()
            # Empty array is valid for specialty with no cases
            if len(response_data) == 0:
                assert isinstance(
                    response_data, list
                ), "Empty response should still be array"

    def _validate_medical_case_schema(
        self, case: dict, expected_specialty_id: str
    ) -> None:
        """Validate individual medical case object matches schema."""
        # Required fields per API contract
        required_fields = [
            "id",
            "title",
            "specialty_id",
            "difficulty_level",
            "presenting_symptoms",
            "learning_objectives",
        ]
        for field in required_fields:
            assert field in case, f"Missing required field: {field}"

        # Validate data types
        assert isinstance(case["id"], str), "id must be string (UUID)"
        assert isinstance(case["title"], str), "title must be string"
        assert isinstance(
            case["specialty_id"], str
        ), "specialty_id must be string (UUID)"
        assert isinstance(
            case["difficulty_level"], str
        ), "difficulty_level must be string"
        assert isinstance(
            case["presenting_symptoms"], list
        ), "presenting_symptoms must be array"
        assert isinstance(
            case["learning_objectives"], list
        ), "learning_objectives must be array"

        # Validate UUID formats
        assert len(case["id"]) == 36, "id should be UUID format (36 chars)"
        assert case["id"].count("-") == 4, "id should contain 4 hyphens (UUID)"
        assert len(case["specialty_id"]) == 36, "specialty_id should be UUID format"

        # Validate specialty_id matches requested specialty
        assert (
            case["specialty_id"] == expected_specialty_id
        ), f"Case specialty_id {case['specialty_id']} doesn't match requested {expected_specialty_id}"

        # Validate difficulty_level enum
        valid_difficulties = ["beginner", "intermediate", "advanced"]
        assert (
            case["difficulty_level"] in valid_difficulties
        ), f"difficulty_level must be one of {valid_difficulties}"

        # Validate arrays contain strings
        for symptom in case["presenting_symptoms"]:
            assert isinstance(symptom, str), "All presenting_symptoms must be strings"

        for objective in case["learning_objectives"]:
            assert isinstance(objective, str), "All learning_objectives must be strings"

        # Validate arrays are not empty
        assert (
            len(case["presenting_symptoms"]) > 0
        ), "presenting_symptoms cannot be empty"
        assert (
            len(case["learning_objectives"]) > 0
        ), "learning_objectives cannot be empty"

        # Validate optional fields
        if "patient_background" in case:
            assert isinstance(
                case["patient_background"], dict
            ), "patient_background must be object"

        if "is_active" in case:
            assert isinstance(case["is_active"], bool), "is_active must be boolean"

        if "created_at" in case:
            assert isinstance(case["created_at"], str), "created_at must be string"
            assert "T" in case["created_at"], "created_at should be ISO datetime format"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.contract,
    pytest.mark.medical_cases,
    pytest.mark.medical_content,
    pytest.mark.tdd,
]


# Test discovery help
def test_contract_test_discoverable():
    """Ensure this contract test is discoverable by test runners."""
    assert True, "Contract test is discoverable"
