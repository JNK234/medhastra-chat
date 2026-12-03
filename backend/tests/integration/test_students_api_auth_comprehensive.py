# ABOUTME: Comprehensive integration tests for Students API authentication flows - implements analysis report specs
# ABOUTME: Tests JWT validation, RLS policies, role-based access, and cross-institution security

"""
Integration test module for Students API Authentication Flow

Implements test specifications from: test_analysis_backend_api_20250911_140000.md

This module tests:
- JWT token validation and authentication flows  
- Role-based access control (student vs trainer)
- Supabase RLS policy enforcement
- Cross-institution access prevention
- Token expiry and invalid token handling
"""

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock
from uuid import uuid4

from src.main import app
from src.database.connection import AuthenticatedUser


@pytest.mark.integration
@pytest.mark.auth
class TestStudentsAPIAuthentication:
    """Integration test suite for Students API authentication flows per analysis report."""

    @pytest.fixture
    def client(self):
        """FastAPI test client for integration testing."""
        return TestClient(app)

    @pytest.fixture
    async def async_client(self):
        """Async test client for advanced authentication testing."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client

    @pytest.fixture
    def student_user_data(self):
        """Student user data for authentication testing."""
        return {
            "user_id": str(uuid4()),
            "email": "student@example.com",
            "institution_id": "institution_123",
            "role": "student",
            "permissions": ["read:own_profile", "update:own_profile", "read:cases"]
        }

    @pytest.fixture 
    def trainer_user_data(self):
        """Trainer user data for authentication testing."""
        return {
            "user_id": str(uuid4()),
            "email": "trainer@example.com", 
            "institution_id": "institution_123",
            "role": "trainer",
            "permissions": ["read:student_profiles", "update:student_profiles", "read:cases", "manage:sessions"]
        }

    @pytest.fixture
    def other_institution_student_data(self):
        """Student from different institution for cross-institution testing."""
        return {
            "user_id": str(uuid4()),
            "email": "student.other-university@example.com",
            "institution_id": "institution_456", 
            "role": "student",
            "permissions": ["read:own_profile", "update:own_profile"]
        }

    @pytest.fixture
    def sample_student_profile(self, student_user_data):
        """Sample student profile data for API responses."""
        return {
            "id": student_user_data["user_id"],
            "email": student_user_data["email"],
            "name": "Test Student",
            "institution_id": student_user_data["institution_id"],
            "year": 3,
            "specialty_interests": ["cardiology", "emergency_medicine"],
            "academic_progress": {
                "completed_cases": 15,
                "total_sessions": 42,
                "average_score": 0.85
            },
            "created_at": "2024-01-15T10:00:00Z",
            "last_login": "2024-09-11T08:30:00Z"
        }

    def test_get_student_profile_own_access_success(self, client, mock_jwt_validation, 
                                                   student_user_data, sample_student_profile):
        """
        Test student successfully accessing their own profile.
        
        Implements: Students API own access success from analysis report
        Given: Valid JWT token for student accessing own profile
        When: GET /students/{id}/profile is called with own student_id
        Then: Profile data is returned with 200 status
        """
        # Arrange
        student_id = student_user_data["user_id"]
        token = "valid-stok"
        
        # Mock JWT validation and database response
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_id
            
            # Mock Supabase query chain
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [sample_student_profile], 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = client.get(
                f"/api/v1/students/{student_id}/profile",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Assert
            assert response.status_code == 200
            profile_data = response.json()
            assert profile_data["id"] == student_id
            assert profile_data["email"] == student_user_data["email"]
            assert profile_data["name"] == "Test Student"
            assert "academic_progress" in profile_data
            assert profile_data["institution_id"] == student_user_data["institution_id"]

    def test_get_student_profile_unauthorized_no_token(self, client):
        """
        Test unauthorized access without authentication token.
        
        Implements: Students API unauthorized access from analysis report
        Given: No Authorization header in request
        When: GET /students/{id}/profile is called
        Then: 401 Unauthorized is returned
        """
        # Arrange
        student_id = str(uuid4())
        
        # Act
        response = client.get(f"/api/v1/students/{student_id}/profile")
        
        # Assert
        assert response.status_code == 401
        error_data = response.json()
        assert "detail" in error_data
        assert "authentication" in error_data["detail"].lower()

    def test_get_student_profile_invalid_token(self, client, invalid_jwt_token):
        """
        Test access with invalid JWT token.
        
        Implements: Students API invalid token handling from analysis report
        Given: Invalid/malformed JWT token
        When: GET /students/{id}/profile is called
        Then: 401 Unauthorized is returned with token error
        """
        # Arrange
        student_id = str(uuid4())
        
        with patch("src.services.auth_service.auth_service.validate_jwt") as mock_validate:
            mock_validate.side_effect = ValueError("Invalid token format")
            
            # Act
            response = client.get(
                f"/api/v1/students/{student_id}/profile",
                headers={"Authorization": f"Bearer {invalid_jwt_token}"}
            )
            
            # Assert
            assert response.status_code == 401
            error_data = response.json()
            assert "invalid" in str(error_data).lower() or "unauthorized" in str(error_data).lower()

    def test_get_student_profile_expired_token(self, client, expired_jwt_token):
        """
        Test access with expired JWT token.
        
        Implements: Students API expired token handling from analysis report
        Given: Expired JWT token
        When: GET /students/{id}/profile is called
        Then: 401 Unauthorized is returned with expiry message
        """
        # Arrange
        student_id = str(uuid4())
        
        with patch("src.services.auth_service.auth_service.validate_jwt") as mock_validate:
            mock_validate.side_effect = ValueError("Token has expired")
            
            # Act
            response = client.get(
                f"/api/v1/students/{student_id}/profile",
                headers={"Authorization": f"Bearer {expired_jwt_token}"}
            )
            
            # Assert
            assert response.status_code == 401
            error_data = response.json()
            assert "expired" in str(error_data).lower() or "unauthorized" in str(error_data).lower()

    def test_get_student_profile_trainer_access_same_institution(self, client, mock_jwt_validation,
                                                                trainer_user_data, sample_student_profile):
        """
        Test trainer successfully accessing student profile from same institution.
        
        Implements: Students API trainer access from analysis report
        Given: Valid trainer JWT token accessing student in same institution
        When: GET /students/{id}/profile is called
        Then: Student profile is returned with 200 status
        """
        # Arrange
        student_id = sample_student_profile["id"]
        token = "valid-ttok"
        
        with mock_jwt_validation(token, trainer_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = trainer_user_data["user_id"]
            
            # Mock database query
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [sample_student_profile], 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = client.get(
                f"/api/v1/students/{student_id}/profile",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Assert
            assert response.status_code == 200
            profile_data = response.json()
            assert profile_data["id"] == student_id
            assert profile_data["email"] == sample_student_profile["email"]

    def test_get_student_profile_forbidden_cross_institution(self, client, mock_jwt_validation,
                                                           student_user_data, other_institution_student_data):
        """
        Test forbidden access across different institutions via RLS.
        
        Implements: Students API cross-institution security from analysis report  
        Given: Valid JWT token but accessing student from different institution
        When: GET /students/{id}/profile is called
        Then: 403 Forbidden or 404 Not Found is returned (RLS blocks access)
        """
        # Arrange
        other_student_id = other_institution_student_data["user_id"]
        token = "valid-stok"
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_user_data["user_id"]
            
            # Mock RLS blocking access (no data returned)
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [], 'error': None})()  # RLS blocks data
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = client.get(
                f"/api/v1/students/{other_student_id}/profile",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Assert - RLS should prevent access
            assert response.status_code in [403, 404]
            if response.status_code == 404:
                # RLS makes it appear as if student doesn't exist
                error_data = response.json()
                assert "not found" in str(error_data).lower()
            else:
                # Explicit forbidden access
                error_data = response.json()
                assert "forbidden" in str(error_data).lower() or "access denied" in str(error_data).lower()

    def test_get_student_profile_student_accessing_other_student(self, client, mock_jwt_validation,
                                                               student_user_data, sample_student_profile):
        """
        Test student cannot access other students' profiles.
        
        Implements: Students API peer access prevention from analysis report
        Given: Valid student JWT token accessing different student profile
        When: GET /students/{id}/profile is called
        Then: 403 Forbidden is returned
        """
        # Arrange
        other_student_id = str(uuid4())  # Different student ID
        token = "valid-stok"
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_user_data["user_id"]
            
            # Mock RLS/permission check failure
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [], 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = client.get(
                f"/api/v1/students/{other_student_id}/profile",
                headers={"Authorization": f"Bearer {token}"}
            )
            
            # Assert
            assert response.status_code in [403, 404]

    @pytest.mark.asyncio
    async def test_update_student_profile_own_access_success(self, async_client, mock_jwt_validation,
                                                           student_user_data, sample_student_profile):
        """
        Test student successfully updating their own profile.
        
        Implements: Students API profile update from analysis report
        Given: Valid JWT token and profile update data
        When: PATCH /students/{id}/profile is called with own student_id  
        Then: Profile is updated and returned with 200 status
        """
        # Arrange
        student_id = student_user_data["user_id"]
        token = "valid-stok"
        update_data = {
            "name": "Updated Student Name",
            "specialty_interests": ["neurology", "psychiatry"],
            "year": 4
        }
        
        updated_profile = {**sample_student_profile, **update_data}
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_id
            
            # Mock successful update
            mock_query = AsyncMock()
            mock_query.update.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [updated_profile], 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = await async_client.patch(
                f"/api/v1/students/{student_id}/profile",
                headers={"Authorization": f"Bearer {token}"},
                json=update_data
            )
            
            # Assert
            assert response.status_code == 200
            profile_data = response.json()
            assert profile_data["name"] == "Updated Student Name"
            assert profile_data["specialty_interests"] == ["neurology", "psychiatry"]
            assert profile_data["year"] == 4

    @pytest.mark.asyncio
    async def test_get_student_progress_with_pagination(self, async_client, mock_jwt_validation,
                                                       student_user_data):
        """
        Test student progress retrieval with pagination.
        
        Implements: Students API pagination from analysis report
        Given: Valid JWT token and pagination parameters
        When: GET /students/{id}/progress is called with limit/offset
        Then: Paginated progress data is returned
        """
        # Arrange
        student_id = student_user_data["user_id"]
        token = "valid-stok"
        
        progress_data = {
            "student_id": student_id,
            "total_sessions": 50,
            "completed_sessions": 42,
            "average_score": 0.87,
            "sessions": [
                {
                    "id": str(uuid4()),
                    "case_title": "Chest Pain Assessment",
                    "completed_at": "2024-09-10T14:30:00Z",
                    "score": 0.92,
                    "phase_completed": "diagnosis"
                },
                {
                    "id": str(uuid4()),
                    "case_title": "Abdominal Pain",
                    "completed_at": "2024-09-09T10:15:00Z", 
                    "score": 0.85,
                    "phase_completed": "treatment_plan"
                }
            ],
            "pagination": {
                "offset": 0,
                "limit": 10,
                "total": 42
            }
        }
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_id
            
            # Mock progress query
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query  
            mock_query.order.return_value = mock_query
            mock_query.limit.return_value = mock_query
            mock_query.offset.return_value = mock_query
            mock_result = type('Result', (), {'data': progress_data, 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = await async_client.get(
                f"/api/v1/students/{student_id}/progress",
                headers={"Authorization": f"Bearer {token}"},
                params={"limit": 10, "offset": 0}
            )
            
            # Assert
            assert response.status_code == 200
            data = response.json()
            assert data["student_id"] == student_id
            assert data["total_sessions"] == 50
            assert data["completed_sessions"] == 42
            assert len(data["sessions"]) == 2
            assert "pagination" in data

    @pytest.mark.asyncio
    async def test_get_student_sessions_filtering(self, async_client, mock_jwt_validation, student_user_data):
        """
        Test student sessions retrieval with filtering.
        
        Implements: Students API session filtering from analysis report
        Given: Valid JWT token and filter parameters
        When: GET /students/{id}/sessions is called with filters
        Then: Filtered session data is returned
        """
        # Arrange
        student_id = student_user_data["user_id"]
        token = "valid-stok"
        
        sessions_data = [
            {
                "id": str(uuid4()),
                "case_title": "Emergency Cardiology",
                "specialty": "cardiology",
                "status": "completed",
                "started_at": "2024-09-11T09:00:00Z",
                "completed_at": "2024-09-11T10:30:00Z",
                "score": 0.88
            },
            {
                "id": str(uuid4()),
                "case_title": "Acute MI Diagnosis",
                "specialty": "cardiology", 
                "status": "completed",
                "started_at": "2024-09-10T14:00:00Z",
                "completed_at": "2024-09-10T15:45:00Z",
                "score": 0.94
            }
        ]
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_id
            
            # Mock filtered sessions query
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_query.filter.return_value = mock_query
            mock_query.order.return_value = mock_query
            mock_result = type('Result', (), {'data': sessions_data, 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act
            response = await async_client.get(
                f"/api/v1/students/{student_id}/sessions",
                headers={"Authorization": f"Bearer {token}"},
                params={
                    "specialty": "cardiology",
                    "status": "completed",
                    "limit": 10
                }
            )
            
            # Assert
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 2
            for session in data:
                assert session["specialty"] == "cardiology"
                assert session["status"] == "completed"

    def test_authentication_header_format_validation(self, client):
        """
        Test various authentication header formats.
        
        Implements: Students API header validation from analysis report
        Given: Different Authorization header formats
        When: API endpoints are called
        Then: Proper validation and error responses are returned
        """
        # Arrange
        student_id = str(uuid4())
        invalid_headers = [
            {"Authorization": "InvalidFormat token123"},  # Wrong scheme
            {"Authorization": "Bearer"},  # Missing token
            {"Authorization": "Bearer   "},  # Empty token
            {"Authorization": "token123"},  # Missing Bearer
            {"Auth": "Bearer token123"},  # Wrong header name
        ]
        
        for headers in invalid_headers:
            # Act
            response = client.get(f"/api/v1/students/{student_id}/profile", headers=headers)
            
            # Assert
            assert response.status_code == 401
            error_data = response.json()
            assert "authorization" in str(error_data).lower() or "authentication" in str(error_data).lower()

    @pytest.mark.asyncio 
    async def test_concurrent_profile_access(self, async_client, mock_jwt_validation, student_user_data, 
                                           sample_student_profile):
        """
        Test concurrent access to student profiles.
        
        Implements: Students API concurrency from analysis report
        Given: Multiple concurrent requests for same student profile
        When: GET /students/{id}/profile is called concurrently
        Then: All requests are handled correctly without race conditions
        """
        # Arrange
        student_id = student_user_data["user_id"]
        token = "valid-stok"
        num_concurrent_requests = 5
        
        with mock_jwt_validation(token, student_user_data), \
             patch("src.services.auth_service.get_current_user_id") as mock_get_user, \
             patch("src.database.connection.supabase_client.service_client.from_") as mock_db:
            
            mock_get_user.return_value = student_id
            
            # Mock database response
            mock_query = AsyncMock()
            mock_query.select.return_value = mock_query
            mock_query.eq.return_value = mock_query
            mock_result = type('Result', (), {'data': [sample_student_profile], 'error': None})()
            mock_query.execute.return_value = mock_result
            mock_db.return_value = mock_query
            
            # Act - Make concurrent requests
            import asyncio
            
            async def make_request():
                return await async_client.get(
                    f"/api/v1/students/{student_id}/profile",
                    headers={"Authorization": f"Bearer {token}"}
                )
            
            tasks = [make_request() for _ in range(num_concurrent_requests)]
            responses = await asyncio.gather(*tasks)
            
            # Assert
            assert len(responses) == num_concurrent_requests
            for response in responses:
                assert response.status_code == 200
                data = response.json()
                assert data["id"] == student_id
                assert data["email"] == student_user_data["email"]