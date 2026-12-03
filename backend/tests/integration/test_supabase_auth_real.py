# ABOUTME: Real Supabase authentication integration tests with actual API calls
# ABOUTME: Tests user registration, login, JWT validation, and session management with live Supabase

import asyncio
import os
import pathlib
from uuid import uuid4

import httpx
import pytest
from dotenv import load_dotenv

# Load environment from root directory
root_env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
if root_env_path.exists():
    load_dotenv(root_env_path)


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.asyncio
class TestSupabaseAuthenticationReal:
    """Real Supabase authentication tests with actual API calls"""

    @pytest.fixture(autouse=True)
    def setup_class(self):
        """Setup test environment and validate configuration"""
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")
        self.supabase_service_key = os.getenv("SUPABASE_SERVICE_KEY")

        # Validate required environment variables
        assert self.supabase_url, "SUPABASE_URL environment variable required"
        assert self.supabase_anon_key, "SUPABASE_ANON_KEY environment variable required"
        assert (
            self.supabase_service_key
        ), "SUPABASE_SERVICE_KEY environment variable required"

        # Use fixed verified test credentials
        self.test_email = "test.student@example.com"
        self.test_password = "fake-pw-01"
        self.test_name = "Test User"

        print(f"🧪 Testing with verified user: {self.test_email}")

    async def test_01_supabase_connection(self):
        """Test basic connection to Supabase"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/rest/v1/",
                headers={"apikey": self.supabase_anon_key},
            )

            # Should return available endpoints or 404 (both indicate connection works)
            assert response.status_code in [
                200,
                404,
            ], f"Supabase connection failed: {response.status_code}"
            print("✅ Supabase connection successful")

    async def test_02_user_login_existing(self):
        """Test login with existing verified user"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/token?grant_type=password",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"email": self.test_email, "password": self.test_password},
            )

            assert response.status_code == 200, f"Login failed: {response.text}"

            data = response.json()
            assert "access_token" in data, "No access token in login response"
            assert "user" in data, "No user data in login response"
            assert (
                data["user"]["email"] == self.test_email
            ), "Email mismatch in response"

            # Store for subsequent tests
            self.access_token = data["access_token"]
            self.refresh_token = data.get("refresh_token")
            self.user_id = data["user"]["id"]

            print(f"✅ User login successful - User ID: {self.user_id}")

    async def test_03_repeat_login_validation(self):
        """Test that repeated logins work correctly"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/token?grant_type=password",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"email": self.test_email, "password": self.test_password},
            )

            assert response.status_code == 200, f"Repeat login failed: {response.text}"

            data = response.json()
            assert "access_token" in data, "No access token in repeat login response"
            assert "user" in data, "No user data in repeat login response"

            # Update tokens
            self.access_token = data["access_token"]
            self.refresh_token = data.get("refresh_token")

            print("✅ Repeat login validation successful")

    async def test_04_jwt_token_validation(self):
        """Test JWT token validation with Supabase"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/auth/v1/user",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Authorization": f"Bearer {self.access_token}",
                },
            )

            assert (
                response.status_code == 200
            ), f"Token validation failed: {response.text}"

            data = response.json()
            assert data["id"] == self.user_id, "User ID mismatch in token validation"
            assert (
                data["email"] == self.test_email
            ), "Email mismatch in token validation"

            print("✅ JWT token validation successful")

    async def test_05_invalid_credentials(self):
        """Test login with invalid credentials"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/token?grant_type=password",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"email": self.test_email, "password": "wrong-pw"},
            )

            assert response.status_code == 400, "Should fail with invalid credentials"

            data = response.json()
            assert "error" in data, "Error message should be present"

            print("✅ Invalid credentials properly rejected")

    async def test_06_invalid_jwt_token(self):
        """Test API call with invalid JWT token"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/auth/v1/user",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Authorization": "Bearer invalid_token_here",
                },
            )

            assert response.status_code == 401, "Should fail with invalid token"

            print("✅ Invalid JWT token properly rejected")

    async def test_07_refresh_token(self):
        """Test token refresh functionality"""
        if not self.refresh_token:
            pytest.skip("No refresh token available")

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/token?grant_type=refresh_token",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"refresh_token": self.refresh_token},
            )

            assert response.status_code == 200, f"Token refresh failed: {response.text}"

            data = response.json()
            assert "access_token" in data, "No new access token in refresh response"

            # Update token
            self.access_token = data["access_token"]

            print("✅ Token refresh successful")

    async def test_08_user_logout(self):
        """Test user logout with Supabase Auth"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/logout",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Authorization": f"Bearer {self.access_token}",
                },
            )

            # Logout can return 200 or 204
            assert response.status_code in [200, 204], f"Logout failed: {response.text}"

            print("✅ User logout successful")

    async def test_09_access_after_logout(self):
        """Test that access is denied after logout"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.supabase_url}/auth/v1/user",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Authorization": f"Bearer {self.access_token}",
                },
            )

            # Should fail after logout
            assert response.status_code == 401, "Should be unauthorized after logout"

            print("✅ Access properly denied after logout")

    async def test_10_new_user_registration(self):
        """Test registration with new random email"""
        test_new_email = f"test-{uuid4().hex[:8]}@example.com"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.supabase_url}/auth/v1/signup",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={
                    "email": test_new_email,
                    "password": "Fake-Pw-1",
                    "data": {"name": "New Test User", "role": "student"},
                },
            )

            # Should succeed with new user registration
            assert (
                response.status_code == 200
            ), f"New user registration failed: {response.text}"

            data = response.json()
            assert "user" in data, "No user data in registration response"
            assert (
                data["user"]["email"] == test_new_email
            ), "Email mismatch in registration"

            print(f"✅ New user registration successful: {test_new_email}")


@pytest.mark.integration
@pytest.mark.supabase
@pytest.mark.asyncio
class TestSupabaseAuthenticationEdgeCases:
    """Edge cases and security tests for Supabase authentication"""

    @pytest.fixture(autouse=True)
    def setup_class(self):
        """Setup test environment"""
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")

        assert self.supabase_url, "SUPABASE_URL environment variable required"
        assert self.supabase_anon_key, "SUPABASE_ANON_KEY environment variable required"

    async def test_malformed_requests(self):
        """Test API handling of malformed requests"""
        async with httpx.AsyncClient() as client:
            # Test missing required fields
            response = await client.post(
                f"{self.supabase_url}/auth/v1/signup",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"email": "test@example.com"},  # Missing password
            )

            assert response.status_code == 422, "Should reject missing password"

            # Test invalid email format
            response = await client.post(
                f"{self.supabase_url}/auth/v1/signup",
                headers={
                    "apikey": self.supabase_anon_key,
                    "Content-Type": "application/json",
                },
                json={"email": "invalid-email", "password": "password123"},
            )

            assert response.status_code == 422, "Should reject invalid email format"

            print("✅ Malformed requests properly rejected")

    async def test_weak_passwords(self):
        """Test password strength validation"""
        weak_passwords = ["123", "password", "abc", ""]

        async with httpx.AsyncClient() as client:
            for weak_password in weak_passwords:
                response = await client.post(
                    f"{self.supabase_url}/auth/v1/signup",
                    headers={
                        "apikey": self.supabase_anon_key,
                        "Content-Type": "application/json",
                    },
                    json={
                        "email": f"test-{uuid4().hex[:8]}@example.com",
                        "password": weak_password,
                    },
                )

                # Should reject weak passwords (422 or 400)
                assert response.status_code in [
                    400,
                    422,
                ], f"Weak password '{weak_password}' should be rejected"

        print("✅ Weak passwords properly rejected")

    async def test_sql_injection_attempts(self):
        """Test protection against SQL injection in auth fields"""
        injection_attempts = [
            "'; DROP TABLE users; --",
            "admin@example.com' OR '1'='1",
            "test@example.com'; UPDATE users SET role='admin' WHERE email='test@example.com'; --",
        ]

        async with httpx.AsyncClient() as client:
            for injection in injection_attempts:
                response = await client.post(
                    f"{self.supabase_url}/auth/v1/token?grant_type=password",
                    headers={
                        "apikey": self.supabase_anon_key,
                        "Content-Type": "application/json",
                    },
                    json={"email": injection, "password": "password123"},
                )

                # Should safely reject without crashing
                assert response.status_code in [
                    400,
                    401,
                    422,
                ], "SQL injection attempt should be safely rejected"

        print("✅ SQL injection attempts safely handled")

    async def test_rate_limiting(self):
        """Test rate limiting on authentication endpoints"""
        async with httpx.AsyncClient() as client:
            # Attempt multiple rapid login attempts
            tasks = []
            for i in range(10):
                task = client.post(
                    f"{self.supabase_url}/auth/v1/token?grant_type=password",
                    headers={
                        "apikey": self.supabase_anon_key,
                        "Content-Type": "application/json",
                    },
                    json={
                        "email": f"nonexistent-{i}@example.com",
                        "password": "wrongpw",
                    },
                )
                tasks.append(task)

            responses = await asyncio.gather(*tasks, return_exceptions=True)

            # Check if any requests were rate limited (429)
            status_codes = [
                r.status_code for r in responses if hasattr(r, "status_code")
            ]
            rate_limited = any(code == 429 for code in status_codes)

            print(f"✅ Rate limiting test complete - Rate limited: {rate_limited}")
            # Note: Rate limiting behavior depends on Supabase configuration
