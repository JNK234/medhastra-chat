# ABOUTME: Contract test for POST /auth/login endpoint authentication
# ABOUTME: Validates API request/response schemas and authentication flow for medical training

from typing import Any

import httpx
import pytest


class TestAuthLoginContract:
    """
    Contract test for POST /auth/login endpoint.
    Tests the API contract defined in api-spec.yaml without requiring implementation.

    CRITICAL: This test MUST FAIL until the actual endpoint is implemented.
    """

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        """HTTP client for testing the API."""
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_login_payload(self) -> dict[str, Any]:
        """Valid login request payload matching API spec."""
        return {
            "email": "student@example.com",
            "password": "SecurePw123",
            "institution_domain": "medhastra.edu",
        }

    @pytest.fixture
    def invalid_payloads(self) -> list[dict[str, Any]]:
        """Invalid payloads to test validation."""
        return [
            {},  # Empty payload
            {"email": "student@example.com"},  # Missing password
            {"password": "SecurePw123"},  # Missing email
            {"email": "invalid-email", "password": "pass"},  # Invalid email format
            {"email": "", "password": ""},  # Empty values
        ]

    def test_login_endpoint_exists(self, client: httpx.Client) -> None:
        """Test that the login endpoint is accessible (will fail until implemented)."""
        response = client.post("/auth/login", json={})

        # Endpoint should exist (not 404) - will fail until implemented
        assert response.status_code != 404, "Login endpoint does not exist"

    def test_login_success_response_contract(
        self, client: httpx.Client, valid_login_payload: dict[str, Any]
    ) -> None:
        """
        Test successful login response matches Supabase authentication contract.

        Expected response (HTTP 200):
        {
            "access_token": "string",
            "refresh_token": "string",
            "user": {
                "id": "uuid",
                "email": "string",
                "name": "string",
                "created_at": "date-time"
            },
            "institution": {
                "id": "uuid",
                "name": "string",
                "domain": "string"
            },
            "role": "string",
            "permissions": ["string"]
        }
        """
        response = client.post("/auth/login", json=valid_login_payload)

        # Should return 200 for valid credentials
        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()

        # Validate response structure matches Supabase authentication contract
        assert "access_token" in response_data, "Missing access_token in response"
        assert "refresh_token" in response_data, "Missing refresh_token in response"
        assert "user" in response_data, "Missing user in response"
        assert "role" in response_data, "Missing role in response"
        assert "permissions" in response_data, "Missing permissions in response"

        # Validate data types
        assert isinstance(
            response_data["access_token"], str
        ), "access_token must be string"
        assert isinstance(
            response_data["refresh_token"], str
        ), "refresh_token must be string"
        assert isinstance(response_data["user"], dict), "user must be object"
        assert isinstance(response_data["role"], str), "role must be string"
        assert isinstance(
            response_data["permissions"], list
        ), "permissions must be array"

        # Validate user object structure
        user_data = response_data["user"]
        assert "id" in user_data, "Missing user.id in response"
        assert "email" in user_data, "Missing user.email in response"
        assert "name" in user_data, "Missing user.name in response"

        # Validate UUID format for user.id (basic check)
        assert len(user_data["id"]) == 36, "user.id should be UUID format"
        assert "-" in user_data["id"], "user.id should contain hyphens (UUID)"

        # Validate tokens are not empty
        assert (
            response_data["access_token"].strip() != ""
        ), "access_token cannot be empty"
        assert (
            response_data["refresh_token"].strip() != ""
        ), "refresh_token cannot be empty"

        # Validate role is valid
        assert response_data["role"] in [
            "student",
            "trainer",
            "admin",
            "super_admin",
        ], "Invalid role value"

        # Validate institution if present
        if "institution" in response_data and response_data["institution"]:
            institution = response_data["institution"]
            assert isinstance(institution, dict), "institution must be object"
            assert "id" in institution, "Missing institution.id"
            assert "name" in institution, "Missing institution.name"
            assert "domain" in institution, "Missing institution.domain"

    def test_login_request_validation(
        self, client: httpx.Client, invalid_payloads: list[dict[str, Any]]
    ) -> None:
        """Test that invalid login requests are properly rejected."""
        for payload in invalid_payloads:
            response = client.post("/auth/login", json=payload)

            # Should return 400 or 422 for validation errors
            assert response.status_code in [
                400,
                422,
            ], f"Invalid payload should be rejected: {payload}"

    def test_login_content_type_validation(self, client: httpx.Client) -> None:
        """Test that endpoint only accepts application/json content type."""

        # Test with wrong content type
        response = client.post(
            "/auth/login",
            data="email=student@example.com&password=password123",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        # Should reject non-JSON content type
        assert response.status_code in [400, 415], "Should reject non-JSON content type"

    def test_login_authentication_failure_contract(self, client: httpx.Client) -> None:
        """Test response for invalid credentials."""
        invalid_credentials = {
            "email": "nonexistent@example.com",
            "password": "wrongpw",
        }

        response = client.post("/auth/login", json=invalid_credentials)

        # Should return 401 for authentication failure
        assert (
            response.status_code == 401
        ), f"Expected 401 for invalid credentials, got {response.status_code}"

    def test_login_required_fields_contract(self, client: httpx.Client) -> None:
        """Test that email and password are required fields per API spec."""
        test_cases = [
            (
                {"password": "test123", "institution_domain": "test.edu"},
                "email",
            ),  # Missing email
            (
                {"email": "test@example.com", "institution_domain": "test.edu"},
                "password",
            ),  # Missing password
            (
                {"email": "test@example.com", "password": "test123"},
                "institution_domain",
            ),  # Missing institution_domain
        ]

        for payload, missing_field in test_cases:
            response = client.post("/auth/login", json=payload)

            # Should return validation error
            assert response.status_code in [
                400,
                422,
            ], f"Should reject missing {missing_field}"

    def test_login_email_format_validation(self, client: httpx.Client) -> None:
        """Test email format validation per API spec."""
        invalid_emails = [
            "notanemail",
            "@example.com",
            "test@",
            "test..test@example.com",
            "test@.com",
        ]

        for invalid_email in invalid_emails:
            payload = {
                "email": invalid_email,
                "password": "ValidPw123",
                "institution_domain": "valid.edu",
            }
            response = client.post("/auth/login", json=payload)

            # Should reject invalid email formats
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid email: {invalid_email}"

    def test_login_response_headers(
        self, client: httpx.Client, valid_login_payload: dict[str, Any]
    ) -> None:
        """Test that response includes proper headers."""
        response = client.post("/auth/login", json=valid_login_payload)

        if response.status_code == 200:
            # Should return JSON content type
            assert "application/json" in response.headers.get(
                "content-type", ""
            ), "Should return JSON content type"

    def test_login_institution_validation(self, client: httpx.Client) -> None:
        """Test that institution domain validation works properly."""
        invalid_institution_payload = {
            "email": "student@example.com",
            "password": "SecurePw123",
            "institution_domain": "invalid-institution.edu",
        }

        response = client.post("/auth/login", json=invalid_institution_payload)

        # Should return 401 or 403 for invalid institution
        assert response.status_code in [
            401,
            403,
        ], "Should reject invalid institution domain"

    def test_login_token_refresh_endpoint(self, client: httpx.Client) -> None:
        """Test that refresh token endpoint exists for token renewal."""
        refresh_payload = {"refresh_token": "valid-rtok"}

        response = client.post("/auth/refresh", json=refresh_payload)

        # Endpoint should exist (not 404)
        assert response.status_code != 404, "Token refresh endpoint should exist"

    def test_login_logout_endpoint(self, client: httpx.Client) -> None:
        """Test that logout endpoint exists."""
        response = client.post(
            "/auth/logout", headers={"Authorization": "Bearer valid-token"}
        )

        # Endpoint should exist (not 404)
        assert response.status_code != 404, "Logout endpoint should exist"

    def test_login_role_based_permissions(
        self, client: httpx.Client, valid_login_payload: dict[str, Any]
    ) -> None:
        """Test that response includes proper role-based permissions."""
        response = client.post("/auth/login", json=valid_login_payload)

        if response.status_code == 200:
            response_data = response.json()

            # Permissions should match role
            role = response_data["role"]
            permissions = response_data["permissions"]

            if role == "student":
                assert (
                    "read:own_data" in permissions
                ), "Students should have read:own_data permission"
            elif role == "trainer":
                assert (
                    "create:medical_cases" in permissions
                    or "edit:medical_cases" in permissions
                ), "Trainers should have case management permissions"
            elif role in ["admin", "super_admin"]:
                assert len(permissions) > 2, "Admins should have multiple permissions"


# Integration with pytest markers for test categorization
pytestmark = [
    pytest.mark.contract,
    pytest.mark.auth,
    pytest.mark.tdd,
    pytest.mark.supabase,
    pytest.mark.security,
]


# Test discovery help
def test_contract_test_discoverable():
    """Ensure this contract test is discoverable by test runners."""
    assert True, "Contract test is discoverable"
