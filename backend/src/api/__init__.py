# ABOUTME: API router initialization for Medhastra medical training endpoints
# ABOUTME: Centralizes all FastAPI routers for the medical training system

from fastapi import APIRouter

from .cases import router as cases_router
from .reports import router as reports_router
from .sessions import router as sessions_router
from .specialties import router as specialties_router
from .streaming import router as streaming_router
from .students import router as students_router

"""
Defines two routers:
- `api_router`: versioned API under `/api/v1`
- `legacy_router`: unversioned routes for backward/test compatibility
"""

# Versioned API router
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(specialties_router)
api_router.include_router(cases_router)
api_router.include_router(sessions_router)
api_router.include_router(streaming_router)
api_router.include_router(students_router)
api_router.include_router(reports_router)

# Unversioned (legacy/test) router
legacy_router = APIRouter()
legacy_router.include_router(specialties_router)
legacy_router.include_router(cases_router)
legacy_router.include_router(sessions_router)
