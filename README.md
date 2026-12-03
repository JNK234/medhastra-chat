# Medhastra - AI-Powered Medical Training Platform

## Technical Architecture Overview

Medhastra is a comprehensive medical education platform that leverages AI agents to provide interactive, personalized training experiences for medical students and healthcare professionals. The system uses a microservices architecture with a FastAPI backend, React frontend, and LangGraph-based AI agents for intelligent medical case simulations.

## Technology Stack

### Backend (Python 3.11+)
- **Framework**: FastAPI 0.104+ with async/await support
- **AI/ML Framework**:
  - LangGraph 0.0.40+ for agent orchestration
  - LangChain 0.1.0+ for LLM integration
  - Support for OpenAI, Anthropic, and Google Gemini models
- **Database**:
  - Supabase (PostgreSQL) for data persistence
  - AsyncPG for async database operations
  - SQLAlchemy 2.0+ ORM with Alembic migrations
- **Authentication**: JWT-based auth with python-jose
- **Real-time**: Server-Sent Events (SSE) for streaming responses
- **Monitoring**: Prometheus metrics, structured logging with structlog

### Frontend (React 19+)
- **Framework**: React 19.1.1 with TypeScript 5.8
- **Build Tool**: Vite 7.1.2 for fast development
- **State Management**: Zustand 5.0.8 for global state
- **Data Fetching**: TanStack Query 5.89 with Axios
- **Routing**: React Router DOM 7.9.1
- **UI Components**:
  - Tailwind CSS 3.4.17 for styling
  - Lucide React for icons
  - Recharts 3.2.1 for data visualization
- **Notifications**: React Hot Toast 2.6.0

## System Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌───────────────┐
│   React SPA     │────▶│  FastAPI     │────▶│   Supabase    │
│   (Frontend)    │◀────│  Backend     │◀────│   Database    │
└─────────────────┘     └──────────────┘     └───────────────┘
                               │
                               ▼
                    ┌──────────────────┐
                    │  LangGraph       │
                    │  Agent System    │
                    ├──────────────────┤
                    │ • Patient Agent  │
                    │ • Student Agent  │
                    │ • Trainer Agent  │
                    └──────────────────┘
```

## Core Components

### 1. AI Agent System
The platform uses three specialized LangGraph agents that work together:

- **Patient Agent**: Simulates realistic patient interactions with configurable medical conditions
- **Student Agent**: Tracks learning progress and provides adaptive feedback
- **Trainer Agent**: Evaluates performance and provides expert medical guidance

These agents communicate through a shared state schema (`GraphState`) that maintains:
- Training phase progression (History → Review → Exam → Differential → Labs → Assessment → Treatment)
- Performance metrics and scoring
- Real-time feedback generation
- Session management

### 2. API Architecture
RESTful API with comprehensive endpoint coverage:

- **Authentication** (`/api/v1/auth/*`): JWT-based auth with refresh tokens
- **Cases** (`/api/v1/cases/*`): Medical case management with difficulty levels
- **Sessions** (`/api/v1/sessions/*`): Learning session orchestration
- **Specialties** (`/api/v1/specialties/*`): Medical specialty categorization
- **Reports** (`/api/v1/reports/*`): Analytics and performance reporting
- **Streaming** (`/api/v1/stream/*`): Real-time SSE for agent interactions

### 3. Security & Middleware Stack
- **Rate Limiting**: Configurable per-endpoint limits with Slowapi
- **CORS**: Environment-aware CORS configuration
- **Security Headers**: CSP, HSTS, X-Frame-Options protection
- **Authentication Middleware**: JWT validation with role-based access control
- **Request Correlation**: UUID-based request tracking for debugging

### 4. Database Schema
PostgreSQL database with comprehensive medical training models:
- Users with role-based permissions (student, trainer, admin)
- Medical cases with specialty categorization
- Training sessions with phase tracking
- Performance metrics and analytics
- Audit logging for compliance

## Key Features

### Medical Training Capabilities
- **Adaptive Learning**: AI agents adjust difficulty based on student performance
- **Comprehensive Case Library**: Multiple specialties with varying complexity
- **Real-time Feedback**: Immediate evaluation during training sessions
- **Progress Tracking**: Detailed analytics on learning outcomes

### Technical Features
- **Pilot Mode**: Bypass institutional requirements for MVP deployments
- **Async Operations**: Full async/await support for scalability
- **Structured Error Handling**: Consistent error responses with remediation hints
- **Environment-based Configuration**: Separate dev/staging/production settings
- **Comprehensive Testing**: Unit, integration, and contract tests with pytest

## Project Structure

```
Medhastra/
├── backend/
│   ├── src/
│   │   ├── agents/          # LangGraph AI agents
│   │   ├── api/             # FastAPI route handlers
│   │   ├── database/        # Database models and connection
│   │   ├── middleware/      # Authentication, security, CORS
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response schemas
│   │   └── services/        # Business logic layer
│   ├── tests/               # Comprehensive test suite
│   └── pyproject.toml       # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── api/            # API client layer
│   │   ├── components/     # Reusable React components
│   │   ├── hooks/          # Custom React hooks
│   │   ├── pages/          # Route components
│   │   ├── store/          # Zustand state management
│   │   └── types/          # TypeScript definitions
│   └── package.json        # Node dependencies
└── docs/                   # Additional documentation
```

## Getting Started

### Prerequisites
- Python 3.11+ with pip
- Node.js 18+ with npm
- PostgreSQL 14+ (via Supabase)
- Docker (optional, for containerized deployment)

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e .
uvicorn src.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### Environment Configuration
Create `.env` files in both backend and frontend directories:

Backend `.env`:
```
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
JWT_SECRET=your_jwt_secret
PILOT_MODE=true  # Enable for MVP without institution requirements
OPENAI_API_KEY=your_openai_key  # For AI agents
```

Frontend `.env`:
```
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_anon_key
```

## Development Workflow

### Code Quality Tools
- **Linting**: Ruff for Python, ESLint for TypeScript
- **Formatting**: Black for Python, Prettier for TypeScript
- **Type Checking**: MyPy for Python, TypeScript compiler
- **Testing**: Pytest with async support, Jest for frontend

### Testing Strategy
```bash
# Backend tests
cd backend
pytest tests/ --cov=src --cov-report=html

# Frontend tests
cd frontend
npm test
```

### API Documentation
- Interactive API docs: http://localhost:8000/docs (Swagger UI)
- Alternative docs: http://localhost:8000/redoc (ReDoc)
- Comprehensive API documentation in `backend/API_DOCUMENTATION.md`

## Deployment Considerations

### Performance Optimization
- Connection pooling for database operations
- Redis caching for frequently accessed data
- CDN for static assets
- SSE for real-time updates instead of WebSockets

### Scalability
- Horizontal scaling with multiple FastAPI workers
- Database read replicas for query distribution
- Agent processing queue with Celery/RabbitMQ
- Kubernetes deployment for container orchestration

### Monitoring & Observability
- Prometheus metrics endpoints
- Structured JSON logging
- Correlation IDs for request tracing
- Health check endpoints for load balancers

## Current Implementation Status

### Working Features ✅
- JWT authentication with refresh tokens
- Medical case listing and retrieval
- Basic session management
- Pilot mode for institution-independent access

### In Progress 🚧
- Complete AI agent integration
- Real-time streaming for agent responses
- Comprehensive analytics dashboard
- Multi-tenant institution support

### Known Issues ⚠️
- Session creation validation errors
- Specialties service internal errors
- Student profile access restrictions
- SSE streaming authentication

## Contributing

Please refer to CONTRIBUTING.md for development guidelines and code standards.

## License

MIT License - See LICENSE file for details

## Support

For issues and feature requests, please use the GitHub issue tracker.

---

**Version**: 1.0.0
**Last Updated**: 2025-09-24