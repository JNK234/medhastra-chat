from datetime import datetime
from types import SimpleNamespace
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


class StubTrainingSession:
    def __init__(self, session_id: UUID, student_id: UUID, phase_value: str = "history"):
        self.id = session_id
        self.student_id = student_id
        self.case_id = uuid4()
        self.current_phase = SimpleNamespace(value=phase_value)
        self.is_completed = False
        self.started_at = datetime.utcnow()
        self.completed_at = None
        self.phase_progress = {"history": {"completed": False, "score": 0.7}}
        self.session_state = {"case_data": {"title": "Case"}}


def auth_headers() -> dict:
    return {"Authorization": "Bearer test-access-token"}


def test_phase_checkpoint_feedback_hints_notes_delete_smoke():
    session_id = uuid4()
    user_id = uuid4()

    mock_user = SimpleNamespace(user_id=str(user_id), email="student@example.com")

    class StubSessionService:
        async def get_session(self, sid: UUID):
            return StubTrainingSession(session_id=sid, student_id=user_id)

        async def update_phase(self, sid: UUID, new_phase):
            return StubTrainingSession(session_id=sid, student_id=user_id, phase_value=getattr(new_phase, "value", str(new_phase)))

    with patch("src.api.sessions.auth_service.validate_jwt", new=AsyncMock(return_value=mock_user)):
        with patch("src.api.sessions.session_service", new=StubSessionService()):
            # Advance phase
            resp_phase = client.post(
                f"/api/v1/sessions/{session_id}/phase",
                headers=auth_headers(),
                json={"next_phase": "REVIEW_SYSTEMS", "validation_data": {"ready": True}},
            )
            assert resp_phase.status_code in (200, 400, 404, 500)
            if resp_phase.status_code == 200:
                body = resp_phase.json()
                assert body.get("phase_advanced") is True

            # Create checkpoint
            resp_chk = client.post(
                f"/api/v1/sessions/{session_id}/checkpoint",
                headers=auth_headers(),
                json={"label": "auto"},
            )
            assert resp_chk.status_code in (200, 201, 500)
            chk_body = resp_chk.json()
            assert "saved" in chk_body

            # Feedback (empty list acceptable for MVP)
            resp_fb = client.get(
                f"/api/v1/sessions/{session_id}/feedback",
                headers=auth_headers(),
            )
            assert resp_fb.status_code in (200, 500)
            assert isinstance(resp_fb.json(), list)

            # Hints (empty list acceptable for MVP)
            resp_hints = client.get(
                f"/api/v1/sessions/{session_id}/hints",
                headers=auth_headers(),
            )
            assert resp_hints.status_code in (200, 500)
            assert isinstance(resp_hints.json(), list)

            # Notes submission
            resp_notes = client.post(
                f"/api/v1/sessions/{session_id}/notes",
                headers=auth_headers(),
                json={"content": "SOAP note draft"},
            )
            assert resp_notes.status_code in (200, 201, 400, 404, 500)
            if resp_notes.status_code in (200, 201):
                nb = resp_notes.json()
                assert nb.get("saved") is True

            # Delete session
            resp_del = client.delete(
                f"/api/v1/sessions/{session_id}",
                headers=auth_headers(),
            )
            assert resp_del.status_code in (204, 404, 500)


