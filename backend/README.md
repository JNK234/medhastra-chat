# Medhastra Backend API

Medical training platform backend built with FastAPI, LangGraph agents, and Supabase.

## Quick Start with Docker

### Prerequisites
- Docker and Docker Compose installed
- Environment file configured (`.env`)

### Launch Backend with Docker

1. **Build the Docker image:**
   ```bash
   cd backend
   docker build -t medhastra-backend .
   ```

2. **Run the container:**
   ```bash
   docker run -d --name medhastra-backend -p 8000:8000 --env-file .env medhastra-backend
   ```

3. **Verify it's running:**
   ```bash
   curl http://localhost:8000/docs
   ```

### Local Development

1. **Install dependencies:**
   ```bash
   pip install -e .
   ```

2. **Start development server:**
   ```bash
   PYTHONPATH=. uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
   ```

## API Endpoints

The backend provides comprehensive medical training APIs:

### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/register` - User registration  
- `POST /api/v1/auth/refresh` - Token refresh
- `GET /api/v1/auth/me` - Get current user

### Medical Cases
- `GET /api/v1/cases/` - List medical cases
- `GET /api/v1/cases/{case_id}` - Get specific case
- `GET /api/v1/cases/recommended` - Get recommended cases
- `GET /api/v1/cases/{case_id}/scenarios` - Get case scenarios

### Training Sessions  
- `GET /api/v1/sessions/` - List training sessions
- `POST /api/v1/sessions/` - Create new session
- `GET /api/v1/sessions/{session_id}` - Get session details
- `POST /api/v1/sessions/{session_id}/chat` - Chat with AI agents
- `GET /api/v1/sessions/{session_id}/checkpoint` - Session checkpoints

### Reports & Analytics
- `GET /api/v1/reports/analytics` - System analytics
- `GET /api/v1/reports/students/{student_id}/reports` - Student reports
- `GET /api/v1/reports/{report_id}` - Specific report
- `POST /api/v1/reports/{report_id}/export` - Export report
- `POST /api/v1/reports/{report_id}/share` - Share report

## Environment Configuration

Required environment variables in `.env`:

```bash
# Supabase Configuration
SUPABASE_URL=your-supabase-url
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_KEY=your-service-key
SUPABASE_JWT_SECRET=your-jwt-secret

# Database
DATABASE_URL=postgresql://user:pass@host:port/db

# LLM Provider (google, openai, anthropic)
LLM_PROVIDER=google
LLM_MODEL_NAME=gemini-2.5-pro
GOOGLE_AI_API_KEY=your-google-ai-key

# Security
SESSION_SECRET=your-session-secret
BCRYPT_ROUNDS=12

# API Configuration  
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1
```

## Testing

**📋 For complete test status, API analysis, and validation results, see: [`tests/README.md`](tests/README.md)**

Run the comprehensive test suite:

```bash
PYTHONPATH=. python -m pytest tests/ -v
```

### Latest Status Summary
✅ **Authentication System** - Fully operational with resolved async/await issues  
✅ **Core Infrastructure** - Supabase integration and database operations working  
⚠️ **API Endpoints** - Some configuration fixes pending

## Architecture

FastAPI-based backend powering the Medhastra medical training platform. Uses Supabase for auth and data, LangGraph agents for training flows, and SSE/WebSocket streaming for real-time interactions.
