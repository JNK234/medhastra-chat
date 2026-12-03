# ABOUTME: Configuration settings for Medhastra backend
# ABOUTME: Centralized configuration management including pilot mode and feature flags

import os
from typing import Any

# Pilot Mode Configuration
# Set to True for MVP/pilot deployments without full institutional requirements
# Set to False for production with full multi-tenant institutional access control
PILOT_MODE = os.getenv("PILOT_MODE", "true").lower() == "true"

def get_config(key: str, default: Any = None) -> Any:
    """Get configuration value with fallback to default"""
    return os.getenv(key, default)

def is_pilot_mode() -> bool:
    """Check if application is running in pilot mode"""
    return PILOT_MODE

# Additional configuration constants
MAX_INSTITUTION_NAME_LENGTH = 200
DEFAULT_INSTITUTION_TYPE = "medical_school"