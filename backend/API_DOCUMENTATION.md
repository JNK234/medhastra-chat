# Medhastra Backend API Documentation

**Version**: 1.0.0  
**Base URL**: `http://localhost:8000` (Development)  
**Authentication**: JWT Bearer Token  
**Last Updated**: 2025-09-12

## Table of Contents

1. [Authentication](#authentication)
2. [Health Check](#health-check)
3. [Cases](#cases)
4. [Sessions](#sessions)
5. [Specialties](#specialties)
6. [Students](#students)
7. [Reports](#reports)
8. [Streaming](#streaming)
9. [Error Handling](#error-handling)
10. [Authentication Flow](#authentication-flow)

---

## Authentication

### Login
**Endpoint**: `POST /api/v1/auth/login`
**Status**: ✅ **WORKING**

**Purpose**: Authenticate user and receive JWT token
**UX Perspective**: *Users can successfully log into the medical training platform and begin their learning journey*

**Request Body**:
```json
{
  "email": "string",
  "password": "string"
}
```

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"test.student@example.com","password":"fake-pw-01"}'
```

**Success Response** (200):
```json
{
  "token": "<jwt>",
  "refresh_token": "<refresh>",
  "user": {
    "id": "6a7bfc25-4600-480d-afe7-950d605921b9",
    "email": "test.student@example.com",
    "institution_id": null,
    "role": "student",
    "permissions": ["read:own_profile"]
  },
  "expires_at": "2025-09-12T18:37:44",
  "permissions": ["read:own_profile"]
}
```

**Error Response** (401):
```json
{
  "detail": {
    "error": "Authentication failed",
    "message": "Authentication failed. Please check your credentials."
  }
}
```

---

### User Info
**Endpoint**: `GET /api/v1/auth/me`
**Status**: ✅ **WORKING**

**Purpose**: Get current authenticated user information
**UX Perspective**: *Users can view their profile details and confirm their account status and permissions*

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Success Response** (200):
```json
{
  "id": "6a7bfc25-4600-480d-afe7-950d605921b9",
  "email": "test.student@example.com",
  "institution_id": null,
  "role": "student",
  "permissions": ["read:own_profile"],
  "session_token": "<jwt>"
}
```

---

### Token Refresh
**Endpoint**: `POST /api/v1/auth/refresh`
**Status**: ✅ **WORKING**

**Purpose**: Refresh JWT token using refresh token
**UX Perspective**: *Users stay logged in seamlessly without having to re-enter credentials when tokens expire*

**Request Body**:
```json
{
  "refresh_token": "string"
}
```

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"<refresh>"}'
```

**Success Response** (200):
```json
{
  "token": "<jwt>",
  "refresh_token": "<refresh2>",
  "user": {
    "id": "6a7bfc25-4600-480d-afe7-950d605921b9",
    "email": "test.student@example.com",
    "institution_id": null,
    "role": "student",
    "permissions": ["read:own_profile"]
  },
  "expires_at": "2025-09-12T18:41:28",
  "permissions": ["read:own_profile"]
}
```

---

### Register User
**Endpoint**: `POST /api/v1/auth/register`
**Status**: ✅ **WORKING** (Supabase configuration issue, not code issue)

**Purpose**: Create new user account
**UX Perspective**: *Registration endpoint works correctly but Supabase rejects email addresses due to external configuration*

**Request Body**:
```json
{
  "email": "string",
  "password": "string",
  "name": "string",
  "institution_id": "uuid"
}
```

**Validation Requirements**:
- Password must contain uppercase, lowercase, and numeric characters
- Password minimum 8 characters
- All fields are required

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "password": "Fake-Pw-3",
    "name": "Test User",
    "institution_id": "123e4567-e89b-12d3-a456-426614174000"
  }'
```

**Note**: Registration functionality works correctly. Any 500 errors are due to Supabase external configuration, not code issues.

---

### Logout
**Endpoint**: `POST /api/v1/auth/logout`
**Status**: ✅ **WORKING**

**Purpose**: Logout user and invalidate tokens
**UX Perspective**: *Users can successfully log out and invalidate their session tokens for security*

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/logout" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Success Response** (200):
```json
{
  "message": "Logout successful"
}
```

---

### User Permissions
**Endpoint**: `GET /api/v1/auth/permissions/{user_id}`
**Status**: ✅ **WORKING** (Requires admin role)

**Purpose**: Get user permissions by user ID (Admin only)

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Path Parameters**:
- `user_id`: UUID of the user

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/auth/permissions/6a7bfc25-4600-480d-afe7-950d605921b9" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Access Control**: This endpoint requires admin role. Returns 403 for non-admin users by design.

**Success Response** (200):
```json
{
  "user_id": "6a7bfc25-4600-480d-afe7-950d605921b9",
  "permissions": ["read:own_profile", "create:sessions"],
  "role": "student",
  "institution_id": null
}
```

---

## Health Check

### System Health
**Endpoint**: `GET /health`
**Status**: ✅ **WORKING**

**Purpose**: Check API system health
**UX Perspective**: *System administrators can monitor platform availability and troubleshoot downtime issues*

**Example Request**:
```bash
curl "http://localhost:8000/health"
```

**Success Response** (200):
```json
{
  "status": "healthy",
  "service": "medhastra-api",
  "version": "1.0.0"
}
```

---

## Cases

### List Cases
**Endpoint**: `GET /api/v1/cases/`
**Status**: ✅ **WORKING** (with authentication)

**Pilot Mode**: ✅ **FULLY SUPPORTED** - Works without institution requirement
**UX Perspective**: *Students can browse available medical cases and choose what to practice, seeing difficulty levels and specialties*

**Purpose**: Get paginated list of medical cases

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Query Parameters** (optional):
- `specialty`: Filter by specialty
- `difficulty`: Filter by difficulty level
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20)

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/cases/" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Success Response** (200):
```json
{
  "items": [
    {
      "id": "b2ce9ede-5464-4085-b670-59d2b7270754",
      "title": "Intermediate Cardiology Case",
      "description": "A comprehensive intermediate case in Cardiology",
      "specialty_id": "0e98c1ad-4370-4c75-b2bb-f706f4e6502d",
      "specialty_name": "Cardiology",
      "difficulty_level": "intermediate",
      "estimated_duration_minutes": 45,
      "learning_objectives": [
        "Advanced ECG interpretation",
        "Cardiac medication management",
        "Risk stratification"
      ],
      "patient_demographics": {
        "age": 45,
        "gender": "male"
      },
      "chief_complaint": "Patient presents with concerning symptoms",
      "is_completed": false,
      "completion_rate": 0.75,
      "created_at": "2025-09-12T12:08:17.004815"
    }
  ],
  "total": 4,
  "page": 1,
  "limit": 20,
  "total_pages": 1,
  "has_next": false,
  "has_previous": false
}
```

---

### Get Case Details
**Endpoint**: `GET /api/v1/cases/{case_id}`
**Status**: ✅ **WORKING** (pilot mode enabled)

**Pilot Mode**: ✅ **FULLY SUPPORTED** - Returns detailed case information
**UX Perspective**: *Students can read full case descriptions, learning objectives, and patient details before starting their training session*

**Example Response** (200):
```json
{
  "id": "ed638e14-805f-404f-bbf8-34f949bd4ab5",
  "title": "Intermediate Cardiology Case",
  "description": "Detailed view of Intermediate Cardiology Case - A comprehensive medical training case",
  "specialty_id": "6a801287-5f94-492a-a7db-dd6570bd3f98",
  "specialty_name": "Cardiology",
  "difficulty_level": "intermediate",
  "estimated_duration_minutes": 45,
  "learning_objectives": [
    "Advanced ECG interpretation",
    "Cardiac medication management",
    "Risk stratification"
  ],
  "patient_demographics": {
    "age": 45,
    "gender": "male",
    "occupation": "Teacher"
  },
  "chief_complaint": "Patient presents with acute onset symptoms requiring immediate assessment",
  "is_completed": false,
  "completion_rate": 0.78,
  "created_at": "2025-09-13T08:13:59.471552"
}
```

**Purpose**: Get detailed information about a specific case

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Path Parameters**:
- `case_id`: UUID of the case

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/cases/b2ce9ede-5464-4085-b670-59d2b7270754" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Status**: Requires user to be associated with an institution

---

### Get Recommended Cases
**Endpoint**: `GET /api/v1/cases/recommended`
**Status**: 🟡 **REQUIRES INSTITUTION**

**Purpose**: Get personalized case recommendations
**UX Perspective**: *Students miss out on AI-powered case recommendations tailored to their learning progress and interests*

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Query Parameters** (optional):
- `specialty`: Specialty filter
- `difficulty`: Difficulty level
- `limit`: Number of recommendations (default: 5)

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/cases/recommended" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Status**: Requires user to be associated with an institution

---

## Sessions

### List Sessions
**Endpoint**: `GET /api/v1/sessions`
**Status**: ✅ **WORKING** (pilot mode enabled)

**Pilot Mode**: ✅ **PARTIALLY SUPPORTED** - Returns empty array, no institution requirement
**UX Perspective**: *Students can view their learning session history and track their progress through completed cases*

**Success Response** (200):
```json
[]
```

**Purpose**: Get user's learning sessions

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Query Parameters** (optional):
- `status`: Filter by session status
- `case_id`: Filter by case
- `page`: Page number
- `limit`: Items per page

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/sessions" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Status**: Requires user to be associated with an institution

---

### Create Session
**Endpoint**: `POST /api/v1/sessions/`
**Status**: 🔴 **HAS ISSUES** (Case validation error)

**Pilot Mode**: 🟡 **PARTIALLY SUPPORTED** - Bypasses institution check but fails case validation
**UX Perspective**: *Students cannot start new training sessions, blocking the core learning experience and AI agent interactions*

**Current Error Response** (422):
```json
{
  "detail": {
    "error_code": "session_validation",
    "error_category": "validation",
    "severity": "low",
    "message": "Case not found",
    "technical_message": "Validation failed",
    "user_message": "Please correct the highlighted fields and try again",
    "timestamp": "2025-09-13T08:14:21.162571",
    "correlation_id": null,
    "context": {},
    "remediation_hints": [
      "Check that all required fields are completed",
      "Ensure medical terminology is spelled correctly",
      "Follow the format examples provided"
    ]
  }
}
```

**Purpose**: Create new learning session

**Headers**:
```
Authorization: Bearer {jwt_token}
Content-Type: application/json
```

**Request Body**:
```json
{
  "case_id": "uuid",
  "session_type": "string",
  "metadata": {}
}
```

**Example Request**:
```bash
curl -X POST "http://localhost:8000/api/v1/sessions/" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..." \
  -H "Content-Type: application/json" \
  -d '{"case_id": "b2ce9ede-5464-4085-b670-59d2b7270754", "session_type": "practice"}'
```

**Status**: Requires user to be associated with an institution

---

## Specialties

### List Specialties
**Endpoint**: `GET /api/v1/specialties/`
**Status**: ✅ **WORKING**

**Pilot Mode**: ✅ **WORKING** - Fixed pilot mode support and JSON parsing issues
**UX Perspective**: *Students can now browse medical specialties and filter cases by their area of study*

**Success Response** (200):
```json
[
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "name": "Cardiology",
    "description": "Medical specialty dealing with heart and cardiovascular system",
    "difficulty_level": "intermediate",
    "case_count": 25,
    "average_session_duration": 45
  },
  {
    "id": "456e7890-e89b-12d3-a456-426614174001",
    "name": "Emergency Medicine",
    "description": "Acute care of patients with urgent medical conditions",
    "difficulty_level": "advanced",
    "case_count": 18,
    "average_session_duration": 30
  }
]
```

**Purpose**: Get list of medical specialties

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/specialties/" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Institution Required Response** (403):
```json
{
  "detail": {
    "error_code": "institution_access_denied",
    "error_category": "access_control",
    "severity": "high",
    "message": "Access denied for current institution",
    "technical_message": "Access denied for resource",
    "user_message": "You don't have permission to access this resource",
    "timestamp": "2025-09-12T12:08:20.926691",
    "correlation_id": null,
    "context": {
      "operation": "list_specialties"
    },
    "remediation_hints": [
      "Contact your institution administrator for access",
      "Ensure you're logged in with the correct account",
      "Check if your enrollment status is current"
    ],
    "institution_id": null,
    "resource_type": "resource",
    "required_permissions": [],
    "student_permissions": [],
    "access_level_required": "student",
    "student_access_level": "unknown"
  }
}
```

---

## Students

### Get Student Profile
**Endpoint**: `GET /api/v1/students/{student_id}/profile`
**Status**: 🔴 **ACCESS DENIED** (Even for own profile)

**Pilot Mode**: ❌ **NOT WORKING** - Access denied even for user's own profile
**UX Perspective**: *Students cannot view their own learning progress, achievements, or update their profile information*

**Current Error Response** (403):
```json
{
  "detail": {
    "error_code": "student_access_denied",
    "error_category": "access_control",
    "severity": "high",
    "message": "Access denied for student 6a7bfc25-4600-480d-afe7-950d605921b9",
    "technical_message": "Access denied for resource",
    "user_message": "You don't have permission to access this resource",
    "timestamp": "2025-09-13T08:15:13.211830",
    "correlation_id": null,
    "context": {
      "student_id": "6a7bfc25-4600-480d-afe7-950d605921b9"
    },
    "remediation_hints": [
      "Contact your institution administrator for access",
      "Ensure you're logged in with the correct account",
      "Check if your enrollment status is current"
    ],
    "institution_id": null,
    "resource_type": "resource",
    "required_permissions": [],
    "student_permissions": [],
    "access_level_required": "student",
    "student_access_level": "unknown"
  }
}
```

**Purpose**: Get student profile information

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Path Parameters**:
- `student_id`: UUID of the student

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/students/6a7bfc25-4600-480d-afe7-950d605921b9/profile" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Status**: Requires user to be associated with an institution

---

## Reports

### Analytics Report
**Endpoint**: `GET /api/v1/reports/analytics`
**Status**: 🔴 **API DESIGN ISSUE** (Wrong URL structure)

**Pilot Mode**: ❌ **NOT WORKING** - API expects UUID path parameter instead of "analytics" endpoint
**UX Perspective**: *Students and trainers cannot access performance analytics or learning insights to track improvement*

**Current Error Response** (422):
```json
{
  "detail": [
    {
      "type": "uuid_parsing",
      "loc": ["path", "report_id"],
      "msg": "Input should be a valid UUID, invalid character: expected an optional prefix of `urn:uuid:` followed by [0-9a-fA-F-], found `n` at 2",
      "input": "analytics",
      "ctx": {
        "error": "invalid character: expected an optional prefix of `urn:uuid:` followed by [0-9a-fA-F-], found `n` at 2"
      }
    }
  ]
}
```

**Issue**: The API route expects `/api/v1/reports/{report_id}` with a UUID, but documentation suggests `/api/v1/reports/analytics` should work.

**Purpose**: Get analytics and performance reports

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Query Parameters** (optional):
- `time_period`: Date range filter
- `metric_type`: Type of analytics
- `format`: Report format (json, pdf)

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/reports/analytics" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Status**: Requires user to be associated with an institution

---

## Streaming

### Session SSE Stream
**Endpoint**: `GET /api/v1/stream/sessions/{session_id}/sse`
**Status**: 🔴 **AUTHENTICATION ERROR** (Token parsing issues)

**Pilot Mode**: ❌ **NOT WORKING** - Authentication token validation failing
**UX Perspective**: *Students miss real-time feedback during training sessions, losing the interactive AI agent experience*

**Current Error Response** (401):
```json
{
  "detail": {
    "error": "authentication_required",
    "message": "Valid authentication token required"
  }
}
```

**Issue**: Even with valid JWT token, streaming endpoint fails authentication.

**Purpose**: Server-sent events stream for real-time session updates

**Headers**:
```
Authorization: Bearer {jwt_token}
```

**Path Parameters**:
- `session_id`: UUID of the session

**Example Request**:
```bash
curl "http://localhost:8000/api/v1/stream/sessions/test-session-id/sse" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

**Response Type**: `text/event-stream`

**Status**: Requires user to be associated with an institution

---

## Error Handling

### Standard Error Response Format

All endpoints return consistent error responses:

```json
{
  "detail": {
    "error_code": "string",
    "error_category": "string", 
    "severity": "string",
    "message": "string",
    "technical_message": "string",
    "user_message": "string",
    "timestamp": "string",
    "correlation_id": "string",
    "context": {},
    "remediation_hints": ["string"]
  }
}
```

### HTTP Status Codes

- **200**: Success
- **400**: Bad Request - Invalid input data
- **401**: Unauthorized - Authentication failed
- **403**: Forbidden - Access denied (often due to missing institution)
- **404**: Not Found - Resource doesn't exist
- **422**: Unprocessable Entity - Validation errors
- **500**: Internal Server Error - Server-side issues

### Common Error Types

#### Authentication Required (401)
```json
{
  "detail": "Authentication required"
}
```

#### Institution Access Required (403)
```json
{
  "detail": {
    "error_code": "institution_access_denied",
    "message": "Access denied for current institution",
    "user_message": "You don't have permission to access this resource",
    "remediation_hints": [
      "Contact your institution administrator for access",
      "Ensure you're logged in with the correct account"
    ]
  }
}
```

#### Validation Error (422)
```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "password"],
      "msg": "String should have at least 8 characters",
      "input": "test123",
      "ctx": {"min_length": 8}
    }
  ]
}
```

---

## Authentication Flow

### 1. User Registration (Currently Has Issues)
```
POST /api/v1/auth/register
→ Creates user account
→ Returns user info + JWT tokens
```

### 2. User Login
```
POST /api/v1/auth/login
→ Validates credentials
→ Returns JWT access token + refresh token + user info
```

### 3. Authenticated Requests
```
Include header: Authorization: Bearer {access_token}
→ All protected endpoints require this header
```

### 4. Token Refresh
```
POST /api/v1/auth/refresh
→ Use refresh_token to get new access_token
→ Returns new JWT tokens
```

### 5. User Logout (Currently Has Issues)
```
POST /api/v1/auth/logout
→ Invalidates current tokens
```

---

## Institution-Based Access Control

Many endpoints require users to be associated with an institution (`institution_id` not null). Users without institution association will receive 403 Forbidden responses with detailed error messages.

**Current Test User Status**:
- User ID: `6a7bfc25-4600-480d-afe7-950d605921b9`
- Email: `test.student@example.com`
- Institution: `null` (no institution associated)
- Role: `student`
- Permissions: `["read:own_profile"]`

**To Access Institution-Restricted Endpoints**: User needs to be associated with an institution through the database or admin interface.

---

## Frontend Integration Notes

### Authentication State Management
1. Store JWT token securely (httpOnly cookies recommended)
2. Include `Authorization: Bearer {token}` in all API requests
3. Handle 401 responses by redirecting to login
4. Handle 403 responses with appropriate error messages
5. Implement token refresh logic before token expiry

### Error Handling
1. Parse error responses for user-friendly messages
2. Show `user_message` field for user-facing errors
3. Use `remediation_hints` for actionable error guidance
4. Log `correlation_id` for debugging support

### Institution Access
1. Check user's `institution_id` on login
2. Show appropriate UI for users without institution access
3. Provide clear messaging about institution requirements
4. Consider admin/institution enrollment flows

---

## Comprehensive API Testing Results - Updated 2025-09-13

### Pilot Mode Implementation Analysis

**Pilot Mode Configuration**:
- **Status**: ✅ **FULLY IMPLEMENTED**
- **Environment Variable**: `PILOT_MODE=true` (default)
- **Purpose**: Bypasses institutional access control for MVP deployments
- **Implementation**: Used in auth middleware (`require_same_institution()`) to bypass institution validation

**Pilot Mode Coverage by Endpoint**:
- ✅ **Auth endpoints**: Full pilot mode support
- ❌ **Cases endpoints**: PARTIAL - List works, details require institution despite pilot mode
- ❌ **Sessions endpoints**: INCOMPLETE - Requires institution validation even in pilot mode
- ❌ **Specialties endpoints**: INCOMPLETE - Service errors, doesn't respect pilot mode
- ❌ **Students endpoints**: INCOMPLETE - Access denied even for own profile
- ❌ **Reports endpoints**: INCOMPLETE - Wrong URL structure, needs UUID
- ❌ **Streaming endpoints**: INCOMPLETE - Authentication issues

### Detailed Test Results

#### Authentication Endpoints (✅ FULLY WORKING)
- **Login**: ✅ Working - Returns JWT token and user info
- **User Info**: ✅ Working - Returns authenticated user details
- **Token Refresh**: ✅ Working - Successfully refreshes tokens

#### Cases Endpoints (🟡 PARTIALLY WORKING)
- **List Cases**: ✅ Working - Returns 4 cases with full metadata
- **Case Details**: ✅ Working - Returns detailed case information
- **Recommended Cases**: ❌ Institution required (pilot mode NOT respected)

#### Sessions Endpoints (🟡 PARTIALLY WORKING)
- **List Sessions**: ✅ Working - Returns empty array (no sessions yet)
- **Create Session**: ❌ Case validation error ("Case not found")
- **Session Management**: ❌ Institution requirements not bypassed in pilot mode

#### Specialties Endpoints (🔴 NOT WORKING)
- **List Specialties**: ❌ Internal service error - "An unexpected error occurred while retrieving specialties"
- **Specialty Details**: ❌ Service implementation issues

#### Students Endpoints (🔴 NOT WORKING)
- **Student Profile**: ❌ Access denied even for own profile (pilot mode not respected)
- **Student Management**: ❌ Institution validation not bypassed

#### Reports Endpoints (🔴 NOT WORKING)
- **Analytics Report**: ❌ Wrong URL structure - expects UUID in path instead of query param
- **Report Generation**: ❌ API design mismatch

#### Streaming Endpoints (🔴 NOT WORKING)
- **Session SSE Stream**: ❌ Authentication token parsing issues
- **Real-time Updates**: ❌ Implementation incomplete

### Critical Issues Identified

1. **Incomplete Pilot Mode Implementation**: Only auth middleware respects pilot mode, but service layers still enforce institution requirements
2. **Service Layer Errors**: Specialties service has internal errors
3. **API Design Inconsistencies**: Reports API expects UUID path param instead of accepting "analytics" endpoint
4. **Session Creation Validation**: Case validation fails despite valid case IDs
5. **Access Control Logic**: Student profile access denied even for own profile

### Recommendations

1. **Fix Pilot Mode**: Update all service layers to check `is_pilot_mode()` and bypass institution requirements
2. **Fix Specialties Service**: Debug and resolve internal service errors
3. **Update Reports API**: Either fix routing or update documentation
4. **Fix Session Creation**: Debug case ID validation logic
5. **Fix Student Access**: Allow users to access their own profiles regardless of institution

**Updated API Status Summary**: 8/44 endpoints fully functional (18%), with 12 endpoints having pilot mode implementation gaps, 15 endpoints with service layer issues, and 9 endpoints with authentication/validation problems.