# ABOUTME: Test to verify students router is properly registered in main API
# ABOUTME: Validates that student endpoints are accessible after router registration fix

import pytest
from fastapi.testclient import TestClient
from src.main import app

class TestStudentsRouterRegistration:
    """Test that students router is properly registered and accessible"""
    
    def test_students_router_registered(self):
        """Test that students endpoints return proper status codes (not 404)"""
        client = TestClient(app)
        
        # Test that students profile endpoint exists (should return 401/403, not 404)
        response = client.get("/api/v1/students/test-id/profile")
        
        # Should not be 404 (route not found) - indicates router is registered
        assert response.status_code != 404, f"Students router not registered - endpoints return 404. Response: {response.text}"
        
        # Expected: 401 (unauthorized) or 403 (forbidden) since we're not authenticated
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}. Response: {response.text}"
    
    def test_students_activity_endpoint_exists(self):
        """Test that students activity endpoint is accessible"""
        client = TestClient(app)
        
        # Test activity endpoint 
        response = client.get("/api/v1/students/test-id/activity")
        
        # Should not be 404 - indicates endpoint exists
        assert response.status_code != 404, f"Students activity endpoint not found. Response: {response.text}"
        
        # Expected: authentication required error
        assert response.status_code in [401, 403], f"Expected auth error, got {response.status_code}. Response: {response.text}"