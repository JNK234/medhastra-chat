import pytest
from uuid import uuid4, UUID
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


class StubTrainingSession:
    def __init__(self, session_id: UUID, student_id: UUID):
        self.id = session_id
        self.student_id = student_id
        self.case_id = uuid4()
        self.current_phase = SimpleNamespace(value="history")
        self.is_completed = False
        self.started_at = datetime.utcnow()
        self.completed_at = None
        self.phase_progress = {"history": {"completed": False, "score": 0.5}}
        self.session_state = {"case_data": {"title": "Test Case"}}


def auth_headers() -> dict:
    return {"Authorization": "Bearer test-access-token"}


def test_session_state_history_score_smoke():
    session_id = uuid4()
    user_id = uuid4()

    # Patch JWT validation to return an authenticated user with matching id
    mock_user = SimpleNamespace(user_id=str(user_id), email="student@example.com")

    # Stub session_service object with async methods used by endpoints
    class StubSessionService:
        async def get_session(self, sid: UUID):
            return StubTrainingSession(session_id=sid, student_id=user_id)

        async def get_session_history(self, sid: UUID):
            return [
                {"role": "student", "content": "Hello", "timestamp": datetime.utcnow().isoformat()},
                {"role": "trainer", "content": "Welcome", "timestamp": datetime.utcnow().isoformat()},
            ]

        async def calculate_session_score(self, sid: UUID):
            return {
                "overall_score": 0.8,
                "phase_scores": {"history": 0.8},
                "completed_phases": 1,
                "total_phases": 3,
            }

    with patch("src.api.sessions.auth_service.validate_jwt", new=AsyncMock(return_value=mock_user)):
        # Inject stub service into module scope expected by endpoints
        with patch("src.api.sessions.session_service", new=StubSessionService()):
            # State endpoint
            resp_state = client.get(f"/api/v1/sessions/{session_id}/state", headers=auth_headers())
            assert resp_state.status_code == 200
            body = resp_state.json()
            assert "current_phase" in body and "messages" in body and "phase_progress" in body

            # History endpoint
            resp_hist = client.get(f"/api/v1/sessions/{session_id}/history", headers=auth_headers())
            assert resp_hist.status_code == 200
            history = resp_hist.json()
            assert isinstance(history, list) and len(history) >= 1
            assert all("role" in m and "content" in m for m in history)

            # Score endpoint
            resp_score = client.get(f"/api/v1/sessions/{session_id}/score", headers=auth_headers())
            assert resp_score.status_code == 200
            score = resp_score.json()
            for key in ("overall_score", "phase_scores", "completed_phases", "total_phases"):
                assert key in score



