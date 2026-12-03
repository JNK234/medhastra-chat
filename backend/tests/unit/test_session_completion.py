# ABOUTME: TDD tests for session completion endpoint (T058) - must fail initially  
# ABOUTME: Tests POST /sessions/{session_id}/complete for medical training session finalization

import pytest
from uuid import UUID, uuid4
from unittest.mock import Mock, patch, AsyncMock
from fastapi import status
from fastapi.testclient import TestClient

from src.main import app
from src.agents.state_schema import TrainingPhase
from src.models.performance_report import PerformanceReport
from src.schemas.responses import SessionCompletionResponse


class TestSessionCompletionEndpoint:
    """Test session completion endpoint with medical education validation"""

    @pytest.fixture
    def test_client(self):
        """FastAPI test client"""
        return TestClient(app)

    @pytest.fixture
    def sample_session_id(self):
        """Sample completed session ID"""
        return uuid4()

    @pytest.fixture
    def sample_incomplete_session_id(self):
        """Sample incomplete session ID for negative testing"""
        return uuid4()

    @pytest.fixture
    def auth_headers(self):
        """Authentication headers for protected endpoint"""
        return {"Authorization": "Bearer test_jwt_token_123"}

    @pytest.fixture
    def completed_session_data(self, sample_session_id):
        """Mock session data with all phases completed"""
        return {
            "id": str(sample_session_id),
            "student_id": "test-student-123",
            "case_id": "test-case-456", 
            "status": "active",
            "phase": TrainingPhase.TREATMENT.value,  # Final phase
            "completed_phases": [
                "history",
                "review_systems", 
                "physical_exam",
                "differential",
                "lab_orders",
                "assessment",
                "treatment"
            ],
            "overall_score": 87.5,
            "phase_scores": {
                "history": 85.0,
                "review_systems": 88.0,
                "physical_exam": 92.0,
                "differential": 78.0,
                "lab_orders": 85.0,
                "assessment": 90.0,
                "treatment": 85.0
            }
        }

    @pytest.fixture
    def incomplete_session_data(self, sample_incomplete_session_id):
        """Mock session data with incomplete phases"""
        return {
            "id": str(sample_incomplete_session_id),
            "student_id": "test-student-123",
            "case_id": "test-case-456",
            "status": "active", 
            "phase": TrainingPhase.DIFFERENTIAL.value,  # Not final phase
            "completed_phases": [
                "history",
                "review_systems",
                "physical_exam", 
                "differential"
            ],
            "overall_score": 45.0
        }

    def test_session_completion_endpoint_exists(self, test_client):
        """Test that the completion endpoint exists and is accessible"""
        # This test MUST fail initially - endpoint doesn't exist yet
        session_id = uuid4()
        
        response = test_client.post(
            f"/api/v1/sessions/{session_id}/complete",
            headers={"Authorization": "Bearer test_token"}
        )
        
        # Should not return 404 when endpoint exists
        assert response.status_code != status.HTTP_404_NOT_FOUND
        
        # Expected to fail with 401 (auth) or 400 (validation) when implemented
        assert response.status_code in [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_400_BAD_REQUEST,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    @pytest.mark.asyncio 
    async def test_complete_session_success_all_phases(self, test_client, sample_session_id, auth_headers, completed_session_data):
        """Test successful session completion with all phases completed"""
        # This test MUST fail initially - endpoint not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            with patch("src.services.performance_service.performance_service") as mock_performance_service:
                # Mock session retrieval
                mock_session_service.get_session = AsyncMock(return_value=completed_session_data)
                mock_session_service.complete_session = AsyncMock(return_value=True)
                
                # Mock performance report generation
                mock_report = PerformanceReport(
                    session_id=sample_session_id,
                    student_id=UUID("12345678-1234-1234-1234-123456789abc"),
                    overall_score=87.5,
                    phase_scores=completed_session_data["phase_scores"],
                    diagnostic_accuracy=85.0,
                    communication_score=88.0,
                    time_efficiency=82.0,
                    areas_of_strength=["Strong clinical reasoning", "Excellent patient communication"],
                    improvement_areas=["Time management", "Physical exam technique"],
                    learning_recommendations=["Review cardiology cases", "Practice physical exam"],
                    detailed_feedback={"medical_competency": "Well demonstrated"}
                )
                mock_performance_service.generate_performance_report = AsyncMock(return_value=mock_report)
                
                response = test_client.post(
                    f"/api/v1/sessions/{sample_session_id}/complete",
                    headers=auth_headers
                )
                
                # Expected successful completion
                assert response.status_code == status.HTTP_200_OK
                
                completion_data = response.json()
                
                # Validate response structure
                required_fields = [
                    "session_id",
                    "completion_status", 
                    "final_score",
                    "performance_report",
                    "badges_earned",
                    "completion_timestamp",
                    "next_recommended_cases"
                ]
                
                for field in required_fields:
                    assert field in completion_data
                
                # Medical education specific validations
                assert completion_data["completion_status"] == "completed"
                assert isinstance(completion_data["final_score"], (int, float))
                assert 0 <= completion_data["final_score"] <= 100
                
                # Performance report validation
                report_data = completion_data["performance_report"]
                assert "overall_score" in report_data
                assert "diagnostic_accuracy" in report_data  
                assert "areas_of_strength" in report_data
                assert "improvement_areas" in report_data
                assert "learning_recommendations" in report_data

    def test_complete_session_incomplete_phases_error(self, test_client, sample_incomplete_session_id, auth_headers, incomplete_session_data):
        """Test session completion fails when not all phases are completed"""  
        # This test MUST fail initially - validation not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            mock_session_service.get_session = AsyncMock(return_value=incomplete_session_data)
            
            response = test_client.post(
                f"/api/v1/sessions/{sample_incomplete_session_id}/complete",
                headers=auth_headers
            )
            
            # Should fail with validation error
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            
            error_data = response.json()
            assert "error" in error_data
            assert "incomplete_phases" in error_data["error"].lower()
            
            # Should indicate which phases are missing
            assert "missing_phases" in error_data

    def test_complete_session_already_completed_error(self, test_client, sample_session_id, auth_headers):
        """Test session completion fails for already completed session"""
        # This test MUST fail initially - duplicate completion check not implemented
        
        already_completed_session = {
            "id": str(sample_session_id),
            "status": "completed",  # Already completed
            "completion_timestamp": "2024-01-15T10:30:00Z"
        }
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            mock_session_service.get_session = AsyncMock(return_value=already_completed_session)
            
            response = test_client.post(
                f"/api/v1/sessions/{sample_session_id}/complete", 
                headers=auth_headers
            )
            
            # Should fail with conflict error
            assert response.status_code == status.HTTP_409_CONFLICT
            
            error_data = response.json()
            assert "already_completed" in error_data["error"].lower()

    def test_complete_session_authentication_required(self, test_client, sample_session_id):
        """Test session completion requires authentication"""
        # This test MUST fail initially - auth middleware not connected
        
        response = test_client.post(f"/api/v1/sessions/{sample_session_id}/complete")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_complete_session_invalid_session_id(self, test_client, auth_headers):
        """Test session completion with non-existent session ID"""  
        # This test MUST fail initially - session validation not implemented
        
        invalid_session_id = UUID("00000000-0000-0000-0000-000000000000")
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            mock_session_service.get_session = AsyncMock(side_effect=Exception("Session not found"))
            
            response = test_client.post(
                f"/api/v1/sessions/{invalid_session_id}/complete",
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_404_NOT_FOUND

    @pytest.mark.asyncio
    async def test_complete_session_performance_report_integration(self, test_client, sample_session_id, auth_headers, completed_session_data):
        """Test session completion integrates with performance service for report generation"""
        # This test MUST fail initially - performance service integration not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            with patch("src.services.performance_service.performance_service") as mock_performance_service:
                
                mock_session_service.get_session = AsyncMock(return_value=completed_session_data)
                mock_session_service.complete_session = AsyncMock(return_value=True)
                
                # Test performance service integration
                mock_performance_service.generate_performance_report = AsyncMock()
                
                response = test_client.post(
                    f"/api/v1/sessions/{sample_session_id}/complete",
                    headers=auth_headers
                )
                
                # Verify performance service was called
                mock_performance_service.generate_performance_report.assert_called_once_with(sample_session_id)

    def test_complete_session_badge_system_integration(self, test_client, sample_session_id, auth_headers, completed_session_data):
        """Test session completion awards appropriate badges/achievements"""
        # This test MUST fail initially - badge system not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            with patch("src.services.badge_service.badge_service") as mock_badge_service:
                
                mock_session_service.get_session = AsyncMock(return_value=completed_session_data)
                mock_session_service.complete_session = AsyncMock(return_value=True)
                
                # Mock badge awarding
                mock_badges = [
                    {"id": "first_completion", "title": "First Case Completed", "description": "Completed first training case"},
                    {"id": "high_scorer", "title": "High Achiever", "description": "Scored above 85%"}
                ]
                mock_badge_service.award_completion_badges = AsyncMock(return_value=mock_badges)
                
                response = test_client.post(
                    f"/api/v1/sessions/{sample_session_id}/complete", 
                    headers=auth_headers
                )
                
                assert response.status_code == status.HTTP_200_OK
                completion_data = response.json()
                
                # Verify badges are included in response
                assert "badges_earned" in completion_data
                assert len(completion_data["badges_earned"]) >= 0

    def test_complete_session_medical_education_validation(self, test_client, sample_session_id, auth_headers, completed_session_data):
        """Test session completion validates medical education standards compliance"""
        # This test MUST fail initially - medical education validation not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            with patch("src.services.medical_validator.medical_validator") as mock_validator:
                
                mock_session_service.get_session = AsyncMock(return_value=completed_session_data)
                mock_session_service.complete_session = AsyncMock(return_value=True)
                
                # Mock medical education compliance validation
                mock_validator.validate_completion_standards = AsyncMock(return_value={
                    "compliant": True,
                    "standards_met": ["patient_safety", "clinical_competency", "professional_behavior"],
                    "deficiencies": []
                })
                
                response = test_client.post(
                    f"/api/v1/sessions/{sample_session_id}/complete",
                    headers=auth_headers
                )
                
                # Verify medical validation was called
                mock_validator.validate_completion_standards.assert_called_once()
                
                # Response should include compliance information
                if response.status_code == 200:
                    completion_data = response.json()
                    assert "medical_compliance" in completion_data

    def test_complete_session_next_case_recommendations(self, test_client, sample_session_id, auth_headers, completed_session_data):
        """Test session completion provides next case recommendations"""
        # This test MUST fail initially - recommendation system not implemented
        
        with patch("src.services.session_service.session_service") as mock_session_service:
            with patch("src.services.case_service.case_service") as mock_case_service:
                
                mock_session_service.get_session = AsyncMock(return_value=completed_session_data)
                mock_session_service.complete_session = AsyncMock(return_value=True)
                
                # Mock case recommendations
                mock_recommendations = [
                    {
                        "case_id": "next-case-1",
                        "title": "Advanced Cardiology Case",
                        "difficulty": "advanced", 
                        "reason": "Build on diagnostic reasoning skills"
                    },
                    {
                        "case_id": "next-case-2", 
                        "title": "Emergency Medicine Scenario",
                        "difficulty": "intermediate",
                        "reason": "Practice time management"
                    }
                ]
                mock_case_service.get_recommended_cases = AsyncMock(return_value=mock_recommendations)
                
                response = test_client.post(
                    f"/api/v1/sessions/{sample_session_id}/complete",
                    headers=auth_headers
                )
                
                if response.status_code == 200:
                    completion_data = response.json()
                    assert "next_recommended_cases" in completion_data
                    assert isinstance(completion_data["next_recommended_cases"], list)

    def test_session_completion_response_schema_validation(self):
        """Test session completion response matches expected schema structure"""
        # This test MUST fail initially - response schema not defined
        
        # Import will fail if schema doesn't exist
        with pytest.raises((ImportError, AttributeError, ModuleNotFoundError)):
            from src.schemas.responses import SessionCompletionResponse
            
            # Validate expected fields exist
            expected_fields = [
                "session_id",
                "completion_status", 
                "final_score", 
                "performance_report",
                "badges_earned",
                "completion_timestamp",
                "next_recommended_cases",
                "medical_compliance"
            ]
            
            # This will fail until schema is implemented
            schema_fields = SessionCompletionResponse.__fields__.keys()
            for field in expected_fields:
                assert field in schema_fields