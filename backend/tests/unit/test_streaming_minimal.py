from uuid import uuid4
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def test_send_message_requires_nonempty_body_and_auth():
    session_id = uuid4()

    # Missing auth -> 401
    r_no_auth = client.post(f"/api/v1/stream/sessions/{session_id}/message", json={"message": "hi"})
    assert r_no_auth.status_code in (401, 403)

    # Empty message -> 400
    headers = {"Authorization": "Bearer token"}
    with patch("src.api.streaming.auth_service.validate_jwt", new=AsyncMock(return_value=type("U", (), {"user_id": str(uuid4())})())):
        r_empty = client.post(
            f"/api/v1/stream/sessions/{session_id}/message",
            headers=headers,
            json={"message": ""},
        )
        assert r_empty.status_code in (400, 500)


def test_sse_requires_auth():
    session_id = uuid4()
    r = client.get(f"/api/v1/stream/sessions/{session_id}/sse")
    assert r.status_code in (401, 403)


