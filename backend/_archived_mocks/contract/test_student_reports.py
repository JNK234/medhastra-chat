# ABOUTME: Contract test for GET /students/{student_id}/reports endpoint - performance reports
# ABOUTME: Validates student performance report listing and schema

import httpx
import pytest


class TestStudentReportsContract:
    """Contract test for GET /students/{student_id}/reports endpoint."""

    BASE_URL = "http://localhost:8000"

    @pytest.fixture
    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.BASE_URL)

    @pytest.fixture
    def valid_student_id(self) -> str:
        return "550e8400-e29b-41d4-a716-446655440000"

    @pytest.fixture
    def auth_headers(self) -> dict[str, str]:
        return {"Authorization": "Bearer mock_jwt_token_for_testing"}

    def test_student_reports_endpoint_exists(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.get(
            f"/students/{valid_student_id}/reports", headers=auth_headers
        )
        assert response.status_code != 404, "Student reports endpoint does not exist"

    def test_student_reports_success_response_contract(
        self, client: httpx.Client, valid_student_id: str, auth_headers: dict[str, str]
    ) -> None:
        response = client.get(
            f"/students/{valid_student_id}/reports", headers=auth_headers
        )

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        response_data = response.json()
        assert isinstance(response_data, list), "Response should be an array of reports"

        for report in response_data:
            required_fields = [
                "id",
                "session_id",
                "student_id",
                "overall_score",
                "generated_at",
            ]
            for field in required_fields:
                assert field in report, f"Missing required field: {field}"

    def test_student_reports_authentication_required(
        self, client: httpx.Client, valid_student_id: str
    ) -> None:
        response = client.get(f"/students/{valid_student_id}/reports")
        assert (
            response.status_code == 401
        ), f"Expected 401 for unauthenticated request, got {response.status_code}"


pytestmark = [pytest.mark.contract, pytest.mark.reports, pytest.mark.tdd]
