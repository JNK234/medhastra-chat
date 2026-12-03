# ABOUTME: Configuration settings for Streamlit testing interface
# ABOUTME: Defines API endpoints, timeouts, and environment settings

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
API_VERSION = "/api/v1"

# Full API URLs
AUTH_API = f"{API_BASE_URL}{API_VERSION}/auth"
SESSIONS_API = f"{API_BASE_URL}{API_VERSION}/sessions"
CASES_API = f"{API_BASE_URL}{API_VERSION}/cases"
SPECIALTIES_API = f"{API_BASE_URL}{API_VERSION}/specialties"
STREAMING_API = f"{API_BASE_URL}{API_VERSION}/stream"

# Request Configuration
REQUEST_TIMEOUT = 30
STREAM_TIMEOUT = 60
MAX_RETRIES = 3

# UI Configuration
PAGE_ICON = "🏥"
PAGE_TITLE = "Medhastra Medical Training"
SIDEBAR_STATE = "expanded"

# Chat Configuration
MAX_MESSAGE_LENGTH = 2000
MESSAGE_HISTORY_LIMIT = 50
AUTO_SCROLL = True

# Session Configuration
SESSION_REFRESH_INTERVAL = 5  # seconds
DEFAULT_SESSION_TYPE = "practice"

# Development/Testing
TEST_MODE = os.getenv("TEST_MODE", "false").lower() == "true"
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "Fake-Pw-2"

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")