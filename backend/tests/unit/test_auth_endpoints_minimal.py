from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient

from src.database.connection import (
    AuthenticatedUser,
    AuthenticationError,
    RateLimitError,
)
from src.main import app
from src.schemas.responses import AuthResponse


client = TestClient(app)


def build_auth_response(email: str = "student@example.com") -> AuthResponse:
    return AuthResponse(
        token="acc-tok-123",
        refresh_token="ref-tok-456",
        user={
            "id": str(uuid4()),
            "email": email,
            "institution_id": None,
            "role": "student",
            "permissions": ["read:own_profile"],
        },
        expires_at=datetime.utcnow() + timedelta(hours=1),
        permissions=["read:own_profile"],
    )


class TestAuthEndpointsMinimal:
    def test_register_success(self):
        with patch("src.api.auth.auth_service.register", new=AsyncMock(return_value=build_auth_response())):
            payload = {
                "email": "new.student@example.com",
                "password": "SecPass!123",
                "name": "New Student",
                "institution_name": "Test Med School",
            }
            response = client.post("/api/v1/auth/register", json=payload)
            assert response.status_code == 200
            data = response.json()
            assert "token" in data and data["token"]
            assert data["user"]["email"] == payload["email"]

    def test_register_rate_limited(self):
        with patch("src.api.auth.auth_service.register", new=AsyncMock(side_effect=RateLimitError("Too many attempts"))):
            payload = {
                "email": "rate.limited@example.com",
                "password": "SecPass!123",
                "name": "RL Student",
                "institution_name": "Test Med School",
            }
            response = client.post("/api/v1/auth/register", json=payload)
            assert response.status_code == 429

    def test_refresh_success(self):
        refreshed = build_auth_response()
        with patch("src.api.auth.auth_service.refresh_token", new=AsyncMock(return_value=refreshed)):
            response = client.post("/api/v1/auth/refresh", json={"refresh_token": "ref-tok-456"})
            assert response.status_code == 200
            data = response.json()
            assert data["token"] == refreshed.token

    def test_refresh_invalid_token(self):
        with patch("src.api.auth.auth_service.refresh_token", new=AsyncMock(side_effect=AuthenticationError("invalid refresh"))):
            response = client.post("/api/v1/auth/refresh", json={"refresh_token": "bad-token"})
            assert response.status_code == 401

    def test_logout_success(self):
        with patch("src.api.auth.auth_service.logout", new=AsyncMock(return_value=True)):
            headers = {"Authorization": "Bearer access-token-123"}
            response = client.post("/api/v1/auth/logout", headers=headers)
            assert response.status_code == 200
            assert response.json()["message"].lower().startswith("success")

    def test_logout_failure(self):
        with patch("src.api.auth.auth_service.logout", new=AsyncMock(return_value=False)):
            headers = {"Authorization": "Bearer access-token-123"}
            response = client.post("/api/v1/auth/logout", headers=headers)
            assert response.status_code == 500

    def test_permissions_forbidden_for_non_admin(self):
        non_admin_user = AuthenticatedUser(
            user_id=str(uuid4()),
            email="student@example.com",
            institution_id=None,
            role="student",
            permissions=["read:own_profile"],
            session_token="acc-tok-123",
        )

        with patch("src.api.auth.auth_service.validate_jwt", new=AsyncMock(return_value=non_admin_user)):
            response = client.get(f"/api/v1/auth/permissions/{uuid4()}", headers={"Authorization": "Bearer token"})
            assert response.status_code == 403

    def test_permissions_success_for_admin(self):
        admin_user = AuthenticatedUser(
            user_id=str(uuid4()),
            email="admin@example.com",
            institution_id=None,
            role="admin",
            permissions=["*"] ,
            session_token="acc-tok-123",
        )

        with patch("src.api.auth.auth_service.validate_jwt", new=AsyncMock(return_value=admin_user)):
            with patch("src.api.auth.auth_service.get_user_permissions", new=AsyncMock(return_value=["manage:users", "read:reports"])):
                response = client.get(f"/api/v1/auth/permissions/{uuid4()}", headers={"Authorization": "Bearer token"})
                assert response.status_code == 200
                body = response.json()
                assert "permissions" in body and isinstance(body["permissions"], list)


