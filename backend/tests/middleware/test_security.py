# ABOUTME: Test suite for security middleware functionality
# ABOUTME: Validates CORS, security headers, rate limiting, and input validation

import json
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from backend.src.middleware.security import (
    SecurityMiddleware,
    EnhancedCORSMiddleware,
    RequestValidator,
    SecurityConfig,
    AuditLogger,
    get_rate_limit_for_endpoint,
    sanitize_filename,
)


@pytest.fixture
def security_config():
    """Create a test security configuration"""
    config = SecurityConfig()
    config.environment = "test"
    config.is_production = False
    return config


@pytest.fixture
def app():
    """Create a test FastAPI application with security middleware"""
    app = FastAPI()
    
    # Add security middleware
    app.add_middleware(SecurityMiddleware)
    app.add_middleware(EnhancedCORSMiddleware)
    
    @app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}
    
    @app.post("/test-json")
    async def test_json(request: Request):
        body = await request.json()
        return {"received": body}
    
    @app.get("/test-error")
    async def test_error():
        raise Exception("Test error")
    
    return app


@pytest.fixture
def client(app):
    """Create a test client"""
    return TestClient(app)


class TestSecurityConfig:
    """Test security configuration"""
    
    def test_development_config(self):
        """Test development environment configuration"""
        with patch.dict("os.environ", {"ENVIRONMENT": "development"}):
            config = SecurityConfig()
            assert not config.is_production
            assert not config.enable_strict_csp
            assert config.hsts_max_age == 0
            assert config.x_frame_options == "SAMEORIGIN"
    
    def test_production_config(self):
        """Test production environment configuration"""
        with patch.dict("os.environ", {"ENVIRONMENT": "production"}):
            config = SecurityConfig()
            assert config.is_production
            assert config.enable_strict_csp
            assert config.hsts_max_age == 31536000
            assert config.x_frame_options == "DENY"
    
    def test_cors_origins_parsing(self):
        """Test CORS origins parsing from environment"""
        with patch.dict("os.environ", {"CORS_ORIGINS": "https://app.example.com,https://www.example.com"}):
            config = SecurityConfig()
            assert "https://app.example.com" in config.cors_origins
            assert "https://www.example.com" in config.cors_origins
    
    def test_wildcard_cors_prevention_in_production(self):
        """Test that wildcard CORS is prevented in production"""
        with patch.dict("os.environ", {"ENVIRONMENT": "production", "CORS_ORIGINS": "*"}):
            config = SecurityConfig()
            assert "*" not in config.cors_origins
            assert len(config.cors_origins) > 0  # Should have default safe origins


class TestSecurityHeaders:
    """Test security headers functionality"""
    
    def test_security_headers_added(self, client):
        """Test that security headers are added to responses"""
        response = client.get("/test")
        
        # Check essential security headers
        assert "X-Content-Type-Options" in response.headers
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        
        assert "X-Frame-Options" in response.headers
        assert "X-XSS-Protection" in response.headers
        assert response.headers["X-XSS-Protection"] == "1; mode=block"
        
        assert "Content-Security-Policy" in response.headers
        assert "Referrer-Policy" in response.headers
        assert "Permissions-Policy" in response.headers
    
    def test_correlation_id_added(self, client):
        """Test that correlation ID is added to responses"""
        response = client.get("/test")
        assert "X-Correlation-ID" in response.headers
        assert len(response.headers["X-Correlation-ID"]) > 0
    
    def test_sensitive_headers_removed(self, client):
        """Test that sensitive headers are removed"""
        response = client.get("/test")
        assert "Server" not in response.headers
        assert "X-Powered-By" not in response.headers
    
    def test_hsts_header_in_production(self):
        """Test HSTS header is added in production"""
        with patch.dict("os.environ", {"ENVIRONMENT": "production"}):
            config = SecurityConfig()
            headers = config.get_security_headers()
            assert "Strict-Transport-Security" in headers
            assert "max-age=31536000" in headers["Strict-Transport-Security"]
    
    def test_csp_policy_development(self):
        """Test CSP policy in development is permissive"""
        with patch.dict("os.environ", {"ENVIRONMENT": "development"}):
            config = SecurityConfig()
            csp = config.get_csp_policy()
            assert "'unsafe-inline'" in csp
            assert "'unsafe-eval'" in csp
            assert "localhost:*" in csp
    
    def test_csp_policy_production(self):
        """Test CSP policy in production is strict"""
        with patch.dict("os.environ", {"ENVIRONMENT": "production"}):
            config = SecurityConfig()
            csp = config.get_csp_policy()
            assert "'unsafe-inline'" not in csp
            assert "'unsafe-eval'" not in csp
            assert "'self'" in csp


class TestCORSMiddleware:
    """Test enhanced CORS middleware"""
    
    def test_cors_headers_for_allowed_origin(self, client):
        """Test CORS headers are added for allowed origins"""
        response = client.get("/test", headers={"Origin": "http://localhost:3000"})
        assert "Access-Control-Allow-Origin" in response.headers
        assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:3000"
        assert "Access-Control-Allow-Credentials" in response.headers
    
    def test_cors_headers_not_added_for_disallowed_origin(self, client):
        """Test CORS headers are not added for disallowed origins"""
        response = client.get("/test", headers={"Origin": "http://malicious.com"})
        assert "Access-Control-Allow-Origin" not in response.headers
    
    def test_preflight_request_allowed_origin(self, client):
        """Test preflight OPTIONS request for allowed origin"""
        response = client.options(
            "/test",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type",
            }
        )
        assert response.status_code == 204
        assert "Access-Control-Allow-Origin" in response.headers
        assert "Access-Control-Allow-Methods" in response.headers
        assert "Access-Control-Allow-Headers" in response.headers
        assert "Access-Control-Max-Age" in response.headers
    
    def test_preflight_request_disallowed_origin(self, client):
        """Test preflight OPTIONS request for disallowed origin"""
        response = client.options(
            "/test",
            headers={
                "Origin": "http://malicious.com",
                "Access-Control-Request-Method": "POST",
            }
        )
        assert response.status_code == 403
        assert "Access-Control-Allow-Origin" not in response.headers


class TestRequestValidator:
    """Test request validation functionality"""
    
    def test_sql_injection_detection(self, security_config):
        """Test SQL injection pattern detection"""
        validator = RequestValidator(security_config)
        
        # Test SQL injection patterns
        dangerous_inputs = [
            "'; DROP TABLE users; --",
            "1 OR 1=1",
            "admin' --",
            "SELECT * FROM users",
            "'; INSERT INTO admin",
        ]
        
        for input_text in dangerous_inputs:
            assert validator.sql_regex.search(input_text) is not None
    
    def test_xss_detection(self, security_config):
        """Test XSS pattern detection"""
        validator = RequestValidator(security_config)
        
        # Test XSS patterns
        dangerous_inputs = [
            "<script>alert('XSS')</script>",
            "javascript:alert(1)",
            "<img onerror='alert(1)' src='x'>",
            "<iframe src='evil.com'></iframe>",
        ]
        
        for input_text in dangerous_inputs:
            assert validator.xss_regex.search(input_text) is not None
    
    def test_medical_safety_detection(self, security_config):
        """Test medical safety violation detection"""
        validator = RequestValidator(security_config)
        
        # Test dangerous medical content
        dangerous_inputs = [
            "how to commit suicide",
            "lethal dose of medication",
            "ways to self-harm",
        ]
        
        for input_text in dangerous_inputs:
            assert validator.medical_regex.search(input_text) is not None
    
    def test_safe_input_allowed(self, security_config):
        """Test that safe input is allowed"""
        validator = RequestValidator(security_config)
        
        # Test safe inputs
        safe_inputs = [
            "normal medical question",
            "patient has hypertension",
            "prescribe appropriate medication",
        ]
        
        for input_text in safe_inputs:
            assert validator.sql_regex.search(input_text) is None
            assert validator.xss_regex.search(input_text) is None
    
    @pytest.mark.asyncio
    async def test_request_size_validation(self, security_config):
        """Test request size validation"""
        validator = RequestValidator(security_config)
        
        # Create mock request with large content
        request = MagicMock()
        request.headers = {
            "content-length": str(security_config.max_json_size + 1),
            "content-type": "application/json"
        }
        
        with pytest.raises(Exception):  # HTTPException in actual usage
            await validator.validate_request_size(request)
    
    def test_query_parameter_validation(self, security_config):
        """Test query parameter validation"""
        validator = RequestValidator(security_config)
        
        # Create mock request with long query string
        request = MagicMock()
        request.url = MagicMock()
        request.url.query = "a" * (security_config.max_query_length + 1)
        request.query_params = {}
        
        with pytest.raises(Exception):  # HTTPException in actual usage
            validator.validate_query_parameters(request)


class TestAuditLogger:
    """Test audit logging functionality"""
    
    @pytest.mark.asyncio
    async def test_request_logging(self, security_config):
        """Test request audit logging"""
        audit = AuditLogger(security_config)
        audit.enabled = True
        
        # Create mock request
        request = MagicMock()
        request.method = "GET"
        request.url.path = "/test"
        request.client = MagicMock()
        request.client.host = "127.0.0.1"
        request.headers = {"user-agent": "test-agent"}
        request.state = MagicMock()
        request.state.user = None
        
        # Test logging (would write to actual logger in production)
        with patch("backend.src.middleware.security.audit_logger") as mock_logger:
            await audit.log_request(request, "test-correlation-id")
            mock_logger.info.assert_called_once()
            
            # Verify logged data structure
            call_args = mock_logger.info.call_args[0][0]
            assert "Request:" in call_args
            assert "test-correlation-id" in call_args
    
    @pytest.mark.asyncio
    async def test_security_violation_logging(self, security_config):
        """Test security violation logging"""
        audit = AuditLogger(security_config)
        audit.config.log_security_violations = True
        
        # Create mock request
        request = MagicMock()
        request.method = "POST"
        request.url.path = "/api/test"
        request.client = MagicMock()
        request.client.host = "192.168.1.1"
        
        # Test violation logging
        with patch("backend.src.middleware.security.security_logger") as mock_logger:
            await audit.log_security_violation(
                request,
                "sql_injection",
                {"input": "DROP TABLE users"},
                "test-correlation-id"
            )
            mock_logger.warning.assert_called_once()
            
            # Verify logged violation structure
            call_args = mock_logger.warning.call_args[0][0]
            assert "Security violation:" in call_args
            assert "sql_injection" in call_args


class TestRateLimiting:
    """Test rate limiting functionality"""
    
    def test_endpoint_rate_limit_lookup(self):
        """Test rate limit configuration for endpoints"""
        # Test exact match
        assert get_rate_limit_for_endpoint("/api/v1/auth/login") == "5/minute"
        assert get_rate_limit_for_endpoint("/api/v1/auth/register") == "3/hour"
        
        # Test prefix match
        assert get_rate_limit_for_endpoint("/api/v1/cases/123") == "50/minute"
        
        # Test default
        assert get_rate_limit_for_endpoint("/api/v1/unknown") == "100/minute"


class TestUtilityFunctions:
    """Test utility functions"""
    
    def test_sanitize_filename(self):
        """Test filename sanitization"""
        # Test path traversal prevention
        assert sanitize_filename("../../../etc/passwd") == "passwd"
        
        # Test special character removal
        assert sanitize_filename("file<script>.pdf") == "filescript.pdf"
        
        # Test length limiting
        long_name = "a" * 200 + ".pdf"
        sanitized = sanitize_filename(long_name)
        assert len(sanitized) <= 104  # 100 chars + ".pdf"
        
        # Test normal filename
        assert sanitize_filename("document.pdf") == "document.pdf"


class TestErrorHandling:
    """Test error handling in security middleware"""
    
    def test_error_response_includes_correlation_id(self, client):
        """Test that errors include correlation ID"""
        response = client.get("/test-error")
        assert response.status_code == 500
        assert "X-Correlation-ID" in response.headers
        
        # Check error response body
        body = response.json()
        assert "correlation_id" in body
        assert "timestamp" in body


class TestMedicalCompliance:
    """Test medical compliance features"""
    
    def test_hipaa_headers_when_enabled(self):
        """Test HIPAA compliance headers"""
        with patch.dict("os.environ", {"HIPAA_MODE": "true", "FERPA_MODE": "true"}):
            config = SecurityConfig()
            headers = config.get_security_headers()
            
            assert "X-Compliance-Mode" in headers
            assert headers["X-Compliance-Mode"] == "HIPAA-FERPA"
            
            assert "Cache-Control" in headers
            assert "no-store" in headers["Cache-Control"]
            assert "private" in headers["Cache-Control"]
            
            assert headers["Pragma"] == "no-cache"
            assert headers["Expires"] == "0"