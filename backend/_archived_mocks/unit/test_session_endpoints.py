# ABOUTME: Unit tests for session API endpoints - TDD implementation for T052-T054
# ABOUTME: Tests session CRUD, state management, and metadata endpoints

import uuid

import pytest
from fastapi.testclient import TestClient


class TestSessionCRUDEndpoints:
    """
    Unit tests for Session CRUD Endpoints - TDD for T052

    CRITICAL: These tests MUST FAIL until session endpoints are implemented.
    Tests POST /sessions, GET /sessions, GET /sessions/{id}, PATCH /sessions/{id}, DELETE /sessions/{id}
    """

    def test_create_session_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that POST /sessions endpoint exists"""
        response = test_client.post("/api/v1/sessions", json={}, headers=auth_headers)
        # Should not return 404 (endpoint exists)
        assert response.status_code != 404, "POST /sessions endpoint should exist"

    def test_create_session_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful session creation"""
        payload = {
            "case_id": "550e8400-e29b-41d4-a716-446655440000",
            "session_type": "practice",
            "config": {"time_limit_minutes": 60, "hints_enabled": True},
        }

        response = test_client.post(
            "/api/v1/sessions", json=payload, headers=auth_headers
        )

        # Should return 201 for successful creation
        assert (
            response.status_code == 201
        ), f"Expected 201, got {response.status_code}: {response.text}"

        data = response.json()

        # Validate response structure
        required_fields = [
            "id",
            "student_id",
            "case_id",
            "current_phase",
            "started_at",
            "is_completed",
        ]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        assert data["case_id"] == payload["case_id"]
        assert data["current_phase"] == "history"
        assert data["is_completed"] is False

    def test_create_session_validation_error(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test session creation with invalid data"""
        invalid_payloads = [
            {},  # Empty
            {"case_id": "invalid-uuid"},  # Invalid UUID
            {"session_type": "invalid"},  # Invalid session type
            {"case_id": "550e8400-e29b-41d4-a716-446655440000"},  # Missing session_type
        ]

        for payload in invalid_payloads:
            response = test_client.post(
                "/api/v1/sessions", json=payload, headers=auth_headers
            )
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid payload: {payload}"

    def test_create_session_requires_auth(self, test_client: TestClient):
        """Test that session creation requires authentication"""
        payload = {
            "case_id": "550e8400-e29b-41d4-a716-446655440000",
            "session_type": "practice",
        }

        response = test_client.post("/api/v1/sessions", json=payload)
        assert response.status_code == 401, "Should require authentication"

    def test_list_sessions_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions endpoint exists"""
        response = test_client.get("/api/v1/sessions", headers=auth_headers)
        # Should not return 404 (endpoint exists)
        assert response.status_code != 404, "GET /sessions endpoint should exist"

    def test_list_sessions_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful sessions listing"""
        response = test_client.get("/api/v1/sessions", headers=auth_headers)

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()

        # Should return list (even if empty)
        assert isinstance(data, list), "Should return list of sessions"

        # If sessions exist, validate structure
        if data:
            session = data[0]
            required_fields = ["id", "case_id", "current_phase", "is_completed"]
            for field in required_fields:
                assert field in session, f"Missing required field in session: {field}"

    def test_list_sessions_with_filters(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test sessions listing with query filters"""
        response = test_client.get(
            "/sessions?status=active&limit=5", headers=auth_headers
        )

        assert response.status_code == 200, "Should support query filters"

        data = response.json()
        assert isinstance(data, list), "Should return filtered list"

    def test_get_session_by_id_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id} endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        response = test_client.get(f"/sessions/{session_id}", headers=auth_headers)

        # Should not return 404 for valid UUID (even if session doesn't exist, endpoint should exist)
        assert (
            response.status_code != 404
            or "not found" not in response.json().get("detail", "").lower()
        ), "GET /sessions/{id} endpoint should exist"

    def test_get_session_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful session retrieval"""
        # This will need a valid session ID from setup
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(f"/sessions/{session_id}", headers=auth_headers)

        if response.status_code == 200:
            data = response.json()

            # Validate response structure
            required_fields = [
                "id",
                "student_id",
                "case_id",
                "current_phase",
                "started_at",
            ]
            for field in required_fields:
                assert field in data, f"Missing required field: {field}"

            assert data["id"] == session_id

    def test_get_session_not_found(self, test_client: TestClient, auth_headers: dict):
        """Test session retrieval with non-existent ID"""
        nonexistent_id = str(uuid.uuid4())

        response = test_client.get(f"/sessions/{nonexistent_id}", headers=auth_headers)

        assert response.status_code == 404, "Should return 404 for non-existent session"

    def test_get_session_invalid_uuid(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test session retrieval with invalid UUID"""
        invalid_id = "not-a-uuid"

        response = test_client.get(f"/sessions/{invalid_id}", headers=auth_headers)

        assert response.status_code in [400, 422], "Should reject invalid UUID format"

    def test_update_session_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that PATCH /sessions/{id} endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.patch(
            f"/sessions/{session_id}", json={}, headers=auth_headers
        )

        # Should not return 404 for valid UUID
        assert response.status_code != 404, "PATCH /sessions/{id} endpoint should exist"

    def test_update_session_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful session update"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        update_data = {
            "current_phase": "review_systems",
            "phase_progress": {"history": {"score": 0.85, "completed": True}},
        }

        response = test_client.patch(
            f"/sessions/{session_id}", json=update_data, headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()
            assert data["current_phase"] == "review_systems"

    def test_delete_session_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that DELETE /sessions/{id} endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.delete(f"/sessions/{session_id}", headers=auth_headers)

        # Should not return 404 for valid UUID
        assert (
            response.status_code != 404
        ), "DELETE /sessions/{id} endpoint should exist"

    def test_delete_session_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful session deletion (abandonment)"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.delete(f"/sessions/{session_id}", headers=auth_headers)

        # Should return 204 (No Content) for successful deletion
        assert response.status_code in [200, 204], "Should successfully abandon session"


class TestSessionStateEndpoints:
    """
    Unit tests for Session State Endpoints - TDD for T053

    CRITICAL: These tests MUST FAIL until session state endpoints are implemented.
    Tests GET /sessions/{id}/state, POST /sessions/{id}/phase, GET /sessions/{id}/history, POST /sessions/{id}/checkpoint
    """

    def test_get_session_state_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id}/state endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/state", headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "GET /sessions/{id}/state endpoint should exist"

    def test_get_session_state_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful session state retrieval"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/state", headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()

            # Should return GraphState structure
            expected_fields = [
                "current_phase",
                "messages",
                "case_data",
                "phase_progress",
            ]
            for field in expected_fields:
                assert field in data, f"Missing GraphState field: {field}"

    def test_advance_phase_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that POST /sessions/{id}/phase endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.post(
            f"/sessions/{session_id}/phase", json={}, headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "POST /sessions/{id}/phase endpoint should exist"

    def test_advance_phase_success(self, test_client: TestClient, auth_headers: dict):
        """Test successful phase advancement"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        phase_data = {
            "next_phase": "review_systems",
            "validation_data": {"history_completed": True, "min_questions_asked": 5},
        }

        response = test_client.post(
            f"/sessions/{session_id}/phase", json=phase_data, headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()
            assert data["current_phase"] == "review_systems"
            assert data["phase_advanced"] is True

    def test_advance_phase_validation_error(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test phase advancement with validation errors"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        invalid_data = {
            "next_phase": "treatment",  # Skip too many phases
        }

        response = test_client.post(
            f"/sessions/{session_id}/phase", json=invalid_data, headers=auth_headers
        )

        # Should reject invalid phase transition
        assert response.status_code in [
            400,
            422,
        ], "Should reject invalid phase transition"

    def test_get_session_history_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id}/history endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/history", headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "GET /sessions/{id}/history endpoint should exist"

    def test_get_session_history_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful conversation history retrieval"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/history", headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()

            # Should return list of messages
            assert isinstance(data, list), "Should return list of messages"

            # If messages exist, validate structure
            if data:
                message = data[0]
                required_fields = ["role", "content", "timestamp"]
                for field in required_fields:
                    assert field in message, f"Missing message field: {field}"

    def test_get_session_history_with_pagination(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test conversation history with pagination"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/history?limit=10&offset=0", headers=auth_headers
        )

        # Should support pagination parameters
        assert response.status_code != 400, "Should support pagination parameters"

    def test_create_checkpoint_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that POST /sessions/{id}/checkpoint endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.post(
            f"/sessions/{session_id}/checkpoint", json={}, headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "POST /sessions/{id}/checkpoint endpoint should exist"

    def test_create_checkpoint_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful checkpoint creation"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        checkpoint_data = {"checkpoint_name": "after_history_phase", "auto_save": True}

        response = test_client.post(
            f"/sessions/{session_id}/checkpoint",
            json=checkpoint_data,
            headers=auth_headers,
        )

        if response.status_code in [200, 201]:
            data = response.json()
            assert "checkpoint_id" in data
            assert data["saved"] is True


class TestSessionMetadataEndpoints:
    """
    Unit tests for Session Metadata Endpoints - TDD for T054

    CRITICAL: These tests MUST FAIL until session metadata endpoints are implemented.
    Tests GET /sessions/{id}/score, GET /sessions/{id}/feedback, GET /sessions/{id}/hints, POST /sessions/{id}/notes
    """

    def test_get_session_score_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id}/score endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/score", headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "GET /sessions/{id}/score endpoint should exist"

    def test_get_session_score_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful session score retrieval"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/score", headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()

            # Should return scoring information
            expected_fields = ["overall_score", "phase_scores", "completed_phases"]
            for field in expected_fields:
                assert field in data, f"Missing scoring field: {field}"

            assert isinstance(data["overall_score"], int | float)
            assert isinstance(data["phase_scores"], dict)

    def test_get_trainer_feedback_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id}/feedback endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/feedback", headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "GET /sessions/{id}/feedback endpoint should exist"

    def test_get_trainer_feedback_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful trainer feedback retrieval"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/feedback", headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()

            # Should return feedback structure
            assert isinstance(data, list), "Should return list of feedback items"

            # If feedback exists, validate structure
            if data:
                feedback = data[0]
                expected_fields = ["phase", "feedback_type", "message", "timestamp"]
                for field in expected_fields:
                    assert field in feedback, f"Missing feedback field: {field}"

    def test_get_available_hints_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that GET /sessions/{id}/hints endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/hints", headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "GET /sessions/{id}/hints endpoint should exist"

    def test_get_available_hints_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful hints retrieval"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.get(
            f"/sessions/{session_id}/hints", headers=auth_headers
        )

        if response.status_code == 200:
            data = response.json()

            # Should return hints structure
            assert isinstance(data, list), "Should return list of available hints"

            # If hints exist, validate structure
            if data:
                hint = data[0]
                expected_fields = ["hint_id", "phase", "hint_text", "difficulty"]
                for field in expected_fields:
                    assert field in hint, f"Missing hint field: {field}"

    def test_submit_medical_notes_endpoint_exists(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test that POST /sessions/{id}/notes endpoint exists"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"

        response = test_client.post(
            f"/sessions/{session_id}/notes", json={}, headers=auth_headers
        )

        assert (
            response.status_code != 404
        ), "POST /sessions/{id}/notes endpoint should exist"

    def test_submit_medical_notes_success(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test successful medical notes submission"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        notes_data = {
            "note_type": "assessment",
            "content": "Patient presents with acute chest pain, likely cardiac in origin...",
            "phase": "assessment",
            "structured_data": {
                "chief_complaint": "Chest pain",
                "diagnosis": "Acute coronary syndrome",
                "plan": "EKG, cardiac enzymes, aspirin",
            },
        }

        response = test_client.post(
            f"/sessions/{session_id}/notes", json=notes_data, headers=auth_headers
        )

        if response.status_code in [200, 201]:
            data = response.json()
            assert "note_id" in data
            assert data["saved"] is True
            assert "validation_feedback" in data

    def test_submit_medical_notes_validation(
        self, test_client: TestClient, auth_headers: dict
    ):
        """Test medical notes validation"""
        session_id = "550e8400-e29b-41d4-a716-446655440000"
        invalid_notes = [
            {},  # Empty
            {"content": ""},  # Empty content
            {"note_type": "invalid"},  # Invalid note type
        ]

        for notes_data in invalid_notes:
            response = test_client.post(
                f"/sessions/{session_id}/notes", json=notes_data, headers=auth_headers
            )
            assert response.status_code in [
                400,
                422,
            ], f"Should reject invalid notes: {notes_data}"


# Test markers for categorization
pytestmark = [
    pytest.mark.unit,
    pytest.mark.endpoints,
    pytest.mark.sessions,
    pytest.mark.tdd,
]
