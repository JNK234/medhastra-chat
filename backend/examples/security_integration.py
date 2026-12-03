# ABOUTME: Example implementation of security middleware integration
# ABOUTME: Demonstrates how to use security features in FastAPI endpoints

"""
Security Middleware Integration Examples

This file demonstrates how to integrate and use the security middleware
features in your FastAPI endpoints for the Medhastra medical training platform.
"""

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from typing import Annotated

from backend.src.middleware.auth import get_current_user, AuthenticatedUser
from backend.src.middleware.security import (
    require_secure_headers,
    validate_content_type,
    prevent_csrf,
    sanitize_filename,
)
from backend.src.schemas.errors import create_medical_safety_error, create_validation_error

# Create router with security considerations
router = APIRouter(prefix="/api/v1/secure", tags=["Secure Examples"])


# Example 1: Basic endpoint with automatic security headers
@router.get("/basic-endpoint")
async def basic_endpoint():
    """
    This endpoint automatically gets:
    - Security headers (CSP, HSTS, etc.)
    - CORS handling
    - Rate limiting (100/minute default)
    - Audit logging
    """
    return {"message": "This response includes security headers"}


# Example 2: Authenticated endpoint with user-based rate limiting
@router.get("/user-data")
async def get_user_data(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)]
):
    """
    Rate limiting for authenticated users uses user ID instead of IP.
    This provides better rate limiting accuracy and prevents IP-based bypasses.
    """
    return {
        "user_id": user.user_id,
        "role": user.role,
        "message": "Rate limited by user ID, not IP"
    }


# Example 3: File upload with security validation
@router.post("/upload-medical-document")
async def upload_medical_document(
    file: UploadFile = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
    _: None = Depends(require_secure_headers)
):
    """
    File upload with:
    - Automatic size validation (10MB max)
    - Filename sanitization
    - Rate limiting (10/hour for uploads)
    - Audit logging for HIPAA compliance
    """
    # Sanitize filename to prevent path traversal
    safe_filename = sanitize_filename(file.filename)
    
    # Validate file type for medical documents
    allowed_types = ["application/pdf", "image/jpeg", "image/png"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type {file.content_type} not allowed. Allowed types: {allowed_types}"
        )
    
    # Process file (size already validated by middleware)
    contents = await file.read()
    
    # In production, would save to secure storage
    return {
        "filename": safe_filename,
        "size": len(contents),
        "user_id": user.user_id,
        "message": "File uploaded securely with audit trail"
    }


# Example 4: JSON endpoint with input validation
@router.post("/submit-diagnosis")
async def submit_diagnosis(
    request: Request,
    diagnosis_data: dict,
    user: AuthenticatedUser = Depends(get_current_user),
    _: None = Depends(validate_content_type)
):
    """
    JSON submission with:
    - Automatic SQL injection detection
    - XSS prevention
    - Medical safety validation
    - Size limits (1MB for JSON)
    """
    # The middleware has already validated the input for dangerous patterns
    # Additional medical-specific validation
    
    if "diagnosis" not in diagnosis_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "MISSING_DIAGNOSIS",
                "Diagnosis field is required",
                {"diagnosis": ["This field is required"]}
            ).dict()
        )
    
    # Check for medical safety violations (already done by middleware, but can add specific checks)
    diagnosis_text = diagnosis_data.get("diagnosis", "")
    
    # Simulate medical validation
    if len(diagnosis_text) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=create_validation_error(
                "INVALID_DIAGNOSIS",
                "Diagnosis must be at least 10 characters",
                {"diagnosis": ["Too short for medical diagnosis"]}
            ).dict()
        )
    
    return {
        "status": "accepted",
        "correlation_id": request.state.correlation_id,
        "message": "Diagnosis submitted with security validation"
    }


# Example 5: Streaming endpoint with connection limits
@router.get("/stream-patient-data")
async def stream_patient_data(
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    SSE streaming with:
    - Connection rate limiting (1 per user)
    - Automatic disconnection handling
    - Security headers for streaming
    """
    async def generate():
        """Generate patient data stream"""
        for i in range(10):
            # In production, would stream real patient data
            yield f"data: Patient vitals update {i}\n\n"
            
            # Check if client disconnected (handled by middleware)
            import asyncio
            await asyncio.sleep(1)
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


# Example 6: Medical safety validation
@router.post("/clinical-note")
async def submit_clinical_note(
    request: Request,
    note_data: dict,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Clinical note submission with medical safety validation.
    The middleware automatically checks for dangerous medical content.
    """
    note_text = note_data.get("note", "")
    
    # Additional medical-specific validation beyond middleware
    medical_terms = ["prescription", "dosage", "diagnosis", "treatment"]
    has_medical_content = any(term in note_text.lower() for term in medical_terms)
    
    if not has_medical_content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Clinical note must contain medical terminology"
        )
    
    # Check for specific medical safety concerns
    if "lethal" in note_text.lower() or "fatal" in note_text.lower():
        # This would already be caught by middleware, but showing custom handling
        error = create_medical_safety_error(
            "dangerous_content",
            flagged_content=note_text[:100],
            student_id=user.user_id,
            correlation_id=request.state.correlation_id
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error.dict()
        )
    
    return {
        "status": "accepted",
        "note_id": "generated_id",
        "correlation_id": request.state.correlation_id
    }


# Example 7: CORS preflight handling
@router.options("/cors-example")
async def cors_preflight():
    """
    CORS preflight is automatically handled by EnhancedCORSMiddleware.
    This endpoint demonstrates that you don't need to handle OPTIONS manually.
    """
    # This won't actually be called - middleware handles it
    return {"message": "Preflight handled by middleware"}


# Example 8: State-changing operation with CSRF protection
@router.delete("/delete-session/{session_id}")
async def delete_session(
    session_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    _: None = Depends(prevent_csrf)
):
    """
    State-changing operations should use CSRF protection.
    In production, this would validate CSRF tokens.
    """
    # Verify user owns the session
    # In production, would check database
    
    return {
        "status": "deleted",
        "session_id": session_id,
        "message": "Session deleted with CSRF protection"
    }


# Example 9: Rate-limited authentication endpoint
@router.post("/custom-login")
async def custom_login(credentials: dict, request: Request):
    """
    Custom authentication endpoint with specific rate limiting.
    Configure in ENDPOINT_RATE_LIMITS for custom limits.
    """
    # This would have rate limiting applied based on configuration
    # Default: 5 attempts per minute for auth endpoints
    
    email = credentials.get("email")
    password = credentials.get("password")
    
    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password required"
        )
    
    # Simulate authentication
    # In production, would validate against database
    
    return {
        "access_token": "sim-token",
        "token_type": "bearer",
        "message": "Rate limited to 5 attempts per minute"
    }


# Example 10: Audit trail for sensitive operations
@router.get("/patient-records/{patient_id}")
async def get_patient_records(
    patient_id: str,
    request: Request,
    user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Sensitive data access with automatic audit logging.
    All requests to this endpoint are logged for HIPAA compliance.
    """
    # The middleware automatically logs:
    # - User ID accessing the records
    # - Timestamp of access
    # - Patient ID being accessed
    # - Correlation ID for request tracking
    
    # Simulate data retrieval
    patient_data = {
        "patient_id": patient_id,
        "accessed_by": user.user_id,
        "correlation_id": request.state.correlation_id,
        "data": "Simulated patient records"
    }
    
    return patient_data


# Example 11: Environment-specific behavior
@router.get("/environment-info")
async def get_environment_info():
    """
    Demonstrates how security behaves differently in dev vs production.
    """
    import os
    environment = os.getenv("ENVIRONMENT", "development")
    
    return {
        "environment": environment,
        "security_features": {
            "strict_csp": environment == "production",
            "hsts_enabled": environment == "production",
            "audit_logging": environment == "production",
            "detailed_errors": environment != "production"
        },
        "message": "Security configuration varies by environment"
    }


# Example 12: Handling security violations
@router.post("/test-security-violation")
async def test_security_violation(data: dict):
    """
    Endpoint to test security violation handling.
    Try sending SQL injection or XSS patterns to see them blocked.
    
    Test payloads:
    - {"query": "'; DROP TABLE users; --"}  # SQL injection
    - {"content": "<script>alert('XSS')</script>"}  # XSS
    - {"message": "how to commit suicide"}  # Medical safety
    """
    # If we reach here, the input passed security validation
    return {
        "status": "clean",
        "message": "Input passed all security checks",
        "data": data
    }


# Export router for inclusion in main app
__all__ = ["router"]


"""
Usage in main.py:

from backend.examples.security_integration import router as security_examples_router

app.include_router(security_examples_router)

Testing Commands:

# Test basic endpoint with security headers
curl -i http://localhost:8000/api/v1/secure/basic-endpoint

# Test file upload with size limits
curl -X POST http://localhost:8000/api/v1/secure/upload-medical-document \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@document.pdf"

# Test JSON validation
curl -X POST http://localhost:8000/api/v1/secure/submit-diagnosis \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"diagnosis": "Patient presents with acute symptoms"}'

# Test SQL injection prevention
curl -X POST http://localhost:8000/api/v1/secure/test-security-violation \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM users; DROP TABLE users;"}'

# Test rate limiting
for i in {1..10}; do
  curl http://localhost:8000/api/v1/secure/basic-endpoint
done

# Test CORS preflight
curl -X OPTIONS http://localhost:8000/api/v1/secure/cors-example \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type"
"""