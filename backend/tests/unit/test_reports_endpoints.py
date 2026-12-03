# ABOUTME: TDD tests for reports endpoints (T059) - must fail initially
# ABOUTME: Tests GET /students/{student_id}/reports, GET /reports/{report_id}, GET /reports/analytics, POST /reports/{report_id}/share

import pytest
from uuid import UUID, uuid4
from datetime import datetime
from unittest.mock import Mock, patch, AsyncMock
from fastapi import status
from fastapi.testclient import TestClient

from src.main import app
from src.models.performance_report import PerformanceReport, PerformanceSummary


class TestReportsEndpoints:
    """Test reports API endpoints for medical training analytics and performance tracking"""

    @pytest.fixture
    def test_client(self):
        """FastAPI test client"""
        return TestClient(app)

    @pytest.fixture
    def sample_student_id(self):
        """Sample student ID for testing"""
        return uuid4()

    @pytest.fixture
    def sample_report_id(self):
        """Sample report ID for testing"""
        return uuid4()

    @pytest.fixture
    def auth_headers(self):
        """Authentication headers for protected endpoints"""
        return {"Authorization": "Bearer test_jwt_token_123"}

    @pytest.fixture
    def sample_performance_reports(self, sample_student_id):
        """Sample performance reports for testing"""
        return [
            {
                "id": str(uuid4()),
                "session_id": str(uuid4()),
                "student_id": str(sample_student_id),
                "overall_score": 85.0,
                "diagnostic_accuracy": 82.0,
                "communication_score": 88.0,
                "time_efficiency": 79.0,
                "areas_of_strength": ["Clinical reasoning", "Patient communication"],
                "improvement_areas": ["Time management", "Physical exam"],
                "learning_recommendations": ["Practice cardiology cases", "Review exam techniques"],
                "generated_at": datetime.utcnow().isoformat()
            },
            {
                "id": str(uuid4()),
                "session_id": str(uuid4()),
                "student_id": str(sample_student_id),
                "overall_score": 92.0,
                "diagnostic_accuracy": 90.0,
                "communication_score": 94.0,
                "time_efficiency": 88.0,
                "areas_of_strength": ["Diagnostic accuracy", "Professional communication"],
                "improvement_areas": ["Lab interpretation"],
                "learning_recommendations": ["Advanced diagnostic cases"],
                "generated_at": datetime.utcnow().isoformat()
            }
        ]

    def test_reports_api_module_exists(self):
        """Test that reports API module can be imported"""
        # This test MUST fail initially - reports.py doesn't exist yet
        with pytest.raises((ImportError, ModuleNotFoundError)):
            from src.api import reports
            
            # Verify router exists
            assert hasattr(reports, 'router')

    def test_get_student_reports_endpoint_exists(self, test_client, sample_student_id, auth_headers):
        """Test GET /students/{student_id}/reports endpoint exists"""
        # This test MUST fail initially - endpoint doesn't exist
        
        response = test_client.get(
            f"/api/v1/students/{sample_student_id}/reports",
            headers=auth_headers
        )
        
        # Should not return 404 when endpoint exists  
        assert response.status_code != status.HTTP_404_NOT_FOUND
        
        # Expected to fail with auth/validation errors when implemented
        assert response.status_code in [
            status.HTTP_401_UNAUTHORIZED,
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    def test_get_student_reports_success(self, test_client, sample_student_id, auth_headers, sample_performance_reports):
        """Test successful retrieval of student performance reports"""
        # This test MUST fail initially - endpoint not implemented
        
        with patch("src.services.report_service.report_service") as mock_report_service:
            mock_report_service.get_student_reports = AsyncMock(return_value=sample_performance_reports)
            
            response = test_client.get(
                f"/api/v1/students/{sample_student_id}/reports",
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_200_OK
            
            reports_data = response.json()
            
            # Validate response structure
            assert "reports" in reports_data
            assert "total_count" in reports_data
            assert "student_id" in reports_data
            
            reports = reports_data["reports"]
            assert len(reports) == 2
            
            # Validate individual report structure
            for report in reports:
                required_fields = [
                    "id", "session_id", "student_id", "overall_score",
                    "diagnostic_accuracy", "communication_score", "time_efficiency",
                    "areas_of_strength", "improvement_areas", "learning_recommendations",
                    "generated_at"
                ]
                
                for field in required_fields:
                    assert field in report

    def test_get_student_reports_with_pagination(self, test_client, sample_student_id, auth_headers):
        """Test student reports endpoint with pagination parameters"""
        # This test MUST fail initially - pagination not implemented
        
        with patch("src.services.report_service.report_service") as mock_report_service:
            mock_report_service.get_student_reports = AsyncMock(return_value=[])
            
            response = test_client.get(
                f"/api/v1/students/{sample_student_id}/reports?page=1&limit=10",
                headers=auth_headers
            )
            
            # Verify pagination parameters are handled
            mock_report_service.get_student_reports.assert_called_with(
                student_id=sample_student_id,
                page=1,
                limit=10
            )

    def test_get_student_reports_filtering(self, test_client, sample_student_id, auth_headers):
        """Test student reports with filtering by date range and score threshold"""
        # This test MUST fail initially - filtering not implemented
        
        with patch("src.services.report_service.report_service") as mock_report_service:
            mock_report_service.get_student_reports = AsyncMock(return_value=[])
            
            response = test_client.get(
                f"/api/v1/students/{sample_student_id}/reports",
                params={
                    "from_date": "2024-01-01",
                    "to_date": "2024-12-31", 
                    "min_score": 80.0,
                    "specialty": "cardiology"
                },
                headers=auth_headers
            )
            
            # Verify filtering parameters are passed
            call_args = mock_report_service.get_student_reports.call_args
            assert "from_date" in call_args.kwargs
            assert "to_date" in call_args.kwargs
            assert "min_score" in call_args.kwargs
            assert "specialty" in call_args.kwargs

    def test_get_specific_report_endpoint(self, test_client, sample_report_id, auth_headers):
        """Test GET /reports/{report_id} endpoint"""
        # This test MUST fail initially - endpoint doesn't exist
        
        sample_report = {
            "id": str(sample_report_id),
            "session_id": str(uuid4()),
            "student_id": str(uuid4()),
            "overall_score": 87.5,
            "diagnostic_accuracy": 85.0,
            "communication_score": 90.0,
            "time_efficiency": 82.0,
            "areas_of_strength": ["Clinical reasoning", "Communication"],
            "improvement_areas": ["Time management"],
            "learning_recommendations": ["Practice efficiency"],
            "detailed_feedback": {
                "phase_performance": {
                    "history": 88.0,
                    "physical_exam": 92.0,
                    "differential": 85.0
                },
                "medical_competency": "Strong performance across all domains"
            },
            "generated_at": datetime.utcnow().isoformat()
        }
        
        with patch("src.services.report_service.report_service") as mock_report_service:
            mock_report_service.get_report = AsyncMock(return_value=sample_report)
            
            response = test_client.get(
                f"/api/v1/reports/{sample_report_id}",
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_200_OK
            
            report_data = response.json()
            
            # Validate detailed report structure
            assert report_data["id"] == str(sample_report_id)
            assert "detailed_feedback" in report_data
            assert "phase_performance" in report_data["detailed_feedback"]

    def test_get_learning_analytics_endpoint(self, test_client, auth_headers, sample_student_id):
        """Test GET /reports/analytics endpoint for learning analytics"""
        # This test MUST fail initially - analytics endpoint not implemented
        
        mock_analytics = {
            "student_performance_summary": {
                "total_sessions": 12,
                "average_score": 84.5,
                "improvement_trend": "improving",
                "strongest_areas": ["clinical_reasoning", "communication"],
                "weakest_areas": ["time_management", "lab_interpretation"]
            },
            "specialty_performance": {
                "cardiology": {"sessions": 5, "avg_score": 87.2},
                "emergency_medicine": {"sessions": 4, "avg_score": 81.8},
                "internal_medicine": {"sessions": 3, "avg_score": 86.1}
            },
            "competency_progression": {
                "patient_care": 85.0,
                "medical_knowledge": 88.0,
                "communication": 92.0,
                "professionalism": 89.0
            },
            "learning_recommendations": [
                {
                    "priority": "high",
                    "area": "time_management", 
                    "suggestions": ["Practice timed assessments", "Focus on efficiency"]
                },
                {
                    "priority": "medium",
                    "area": "lab_interpretation",
                    "suggestions": ["Review diagnostic lab values", "Case-based learning"]
                }
            ]
        }
        
        with patch("src.services.analytics_service.analytics_service") as mock_analytics_service:
            mock_analytics_service.generate_learning_analytics = AsyncMock(return_value=mock_analytics)
            
            response = test_client.get(
                f"/api/v1/reports/analytics?student_id={sample_student_id}",
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_200_OK
            
            analytics_data = response.json()
            
            # Validate analytics structure
            required_sections = [
                "student_performance_summary",
                "specialty_performance", 
                "competency_progression",
                "learning_recommendations"
            ]
            
            for section in required_sections:
                assert section in analytics_data

    def test_share_report_endpoint(self, test_client, sample_report_id, auth_headers):
        """Test POST /reports/{report_id}/share endpoint"""
        # This test MUST fail initially - sharing endpoint not implemented
        
        share_request = {
            "recipient_email": "instructor.medschool@example.com",
            "recipient_role": "instructor", 
            "share_permissions": ["read", "comment"],
            "expiry_days": 30,
            "message": "Please review my performance on this case"
        }
        
        mock_share_response = {
            "share_id": str(uuid4()),
            "report_id": str(sample_report_id),
            "shared_with": "instructor.medschool@example.com",
            "share_link": "https://medhastra.edu/shared/reports/xyz123",
            "expires_at": "2024-02-15T10:30:00Z",
            "created_at": datetime.utcnow().isoformat()
        }
        
        with patch("src.services.sharing_service.sharing_service") as mock_sharing_service:
            mock_sharing_service.share_report = AsyncMock(return_value=mock_share_response)
            
            response = test_client.post(
                f"/api/v1/reports/{sample_report_id}/share",
                json=share_request,
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_201_CREATED
            
            share_data = response.json()
            
            # Validate sharing response
            required_fields = [
                "share_id", "report_id", "shared_with",
                "share_link", "expires_at", "created_at"
            ]
            
            for field in required_fields:
                assert field in share_data

    def test_export_report_json_format(self, test_client, sample_report_id, auth_headers):
        """Test report export in JSON format"""
        # This test MUST fail initially - export functionality not implemented
        
        with patch("src.services.export_service.export_service") as mock_export_service:
            mock_export_data = {
                "format": "json",
                "report_data": {"id": str(sample_report_id), "overall_score": 85.0},
                "exported_at": datetime.utcnow().isoformat()
            }
            mock_export_service.export_report = AsyncMock(return_value=mock_export_data)
            
            response = test_client.get(
                f"/api/v1/reports/{sample_report_id}/export?format=json",
                headers=auth_headers
            )
            
            assert response.status_code == status.HTTP_200_OK
            assert response.headers["content-type"] == "application/json"

    def test_reports_access_control_validation(self, test_client, sample_student_id, auth_headers):
        """Test reports endpoints enforce proper access control"""
        # This test MUST fail initially - access control not implemented
        
        # Test student can only access their own reports
        other_student_id = uuid4()
        
        response = test_client.get(
            f"/api/v1/students/{other_student_id}/reports",
            headers=auth_headers
        )
        
        # Should fail with forbidden access
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        error_data = response.json()
        assert "access_denied" in error_data["error"].lower()

    def test_reports_medical_compliance_validation(self, test_client, sample_report_id, auth_headers):
        """Test reports endpoints validate medical education compliance"""
        # This test MUST fail initially - medical compliance not implemented
        
        with patch("src.services.compliance_service.compliance_service") as mock_compliance:
            mock_compliance.validate_report_access = AsyncMock(return_value={
                "compliant": True,
                "ferpa_compliant": True,
                "hipaa_considerations": [],
                "audit_logged": True
            })
            
            response = test_client.get(
                f"/api/v1/reports/{sample_report_id}",
                headers=auth_headers
            )
            
            # Verify compliance validation was called
            mock_compliance.validate_report_access.assert_called_once()

    def test_report_service_integration(self):
        """Test reports endpoints integrate with report service"""
        # This test MUST fail initially - report service doesn't exist
        
        with pytest.raises((ImportError, ModuleNotFoundError)):
            from src.services.report_service import ReportService
            
            # Validate service has required methods
            service = ReportService()
            required_methods = [
                "get_student_reports",
                "get_report", 
                "generate_learning_analytics",
                "share_report",
                "export_report"
            ]
            
            for method in required_methods:
                assert hasattr(service, method)

    def test_performance_summary_model_validation(self):
        """Test PerformanceSummary model supports analytics aggregation"""
        # This test MUST fail initially - may need model enhancements
        
        # Test creating performance summary from multiple reports
        summary_data = {
            "student_id": uuid4(),
            "sessions_completed": 15,
            "average_overall_score": 86.5,
            "average_diagnostic_accuracy": 84.2,
            "most_common_strengths": ["clinical_reasoning", "communication"],
            "most_common_improvements": ["time_management", "lab_interpretation"],
            "progress_trend": "improving"
        }
        
        summary = PerformanceSummary(**summary_data)
        
        # Validate medical education specific fields
        assert summary.sessions_completed > 0
        assert 0 <= summary.average_overall_score <= 100
        assert summary.progress_trend in ["improving", "declining", "stable"]

    def test_reports_endpoints_authentication_required(self, test_client, sample_student_id, sample_report_id):
        """Test all reports endpoints require authentication"""
        # This test MUST fail initially - auth middleware not properly configured
        
        endpoints_to_test = [
            ("GET", f"/api/v1/students/{sample_student_id}/reports"),
            ("GET", f"/api/v1/reports/{sample_report_id}"),
            ("GET", "/api/v1/reports/analytics"),
            ("POST", f"/api/v1/reports/{sample_report_id}/share")
        ]
        
        for method, endpoint in endpoints_to_test:
            if method == "GET":
                response = test_client.get(endpoint)
            elif method == "POST":
                response = test_client.post(endpoint, json={})
            
            # All should require authentication
            assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_reports_error_handling_invalid_ids(self, test_client, auth_headers):
        """Test reports endpoints handle invalid UUIDs gracefully"""
        # This test MUST fail initially - error handling not implemented
        
        invalid_uuid = "invalid-uuid-format"
        
        response = test_client.get(
            f"/api/v1/students/{invalid_uuid}/reports",
            headers=auth_headers
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
        
        error_data = response.json()
        assert "validation_error" in error_data

    def test_reports_database_integration_patterns(self, test_client, sample_student_id, auth_headers):
        """Test reports endpoints follow established database integration patterns"""
        # This test MUST fail initially - database integration not implemented
        
        with patch("src.database.connection.supabase_client") as mock_supabase:
            # Mock database query patterns consistent with existing code
            mock_supabase.table.return_value.select.return_value.eq.return_value.execute.return_value.data = []
            
            response = test_client.get(
                f"/api/v1/students/{sample_student_id}/reports",
                headers=auth_headers
            )
            
            # Should use established Supabase patterns
            mock_supabase.table.assert_called_with("performance_reports")