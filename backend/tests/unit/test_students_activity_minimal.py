from uuid import uuid4

from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def test_students_activity_requires_auth_and_returns_ok_with_auth():
    student_id = uuid4()

    # Without auth -> 401/403 depending on middleware
    r_no_auth = client.get(f"/api/v1/students/{student_id}/activity")
    assert r_no_auth.status_code in (401, 403)

    # With any bearer token -> 200 and minimal payload
    headers = {"Authorization": "Bearer test.token.payload"}
    r_ok = client.get(f"/api/v1/students/{student_id}/activity", headers=headers)
    assert r_ok.status_code == 200
    body = r_ok.json()
    assert body.get("student_id") == str(student_id)
    assert body.get("status") == "ok"


