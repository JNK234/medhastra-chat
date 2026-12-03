# ABOUTME: API client for interacting with Medhastra backend services
# ABOUTME: Provides authenticated HTTP requests and response handling

import requests
from typing import Optional, Dict, Any, List, Union
import streamlit as st
from config import API_BASE_URL, API_VERSION, REQUEST_TIMEOUT

class APIClient:
    """HTTP client for Medhastra backend API"""
    
    def __init__(self):
        self.base_url = API_BASE_URL
        self.api_version = API_VERSION
        self.session = requests.Session()
        
    def set_auth_token(self, token: str):
        """Set authorization token for all requests"""
        self.session.headers.update({
            "Authorization": f"Bearer {token}"
        })
    
    def clear_auth_token(self):
        """Remove authorization token"""
        self.session.headers.pop("Authorization", None)
    
    def _handle_response(self, response: requests.Response) -> Optional[Dict[str, Any]]:
        """Handle API response and errors"""
        try:
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            if response.status_code == 401:
                st.session_state.authenticated = False
                st.error("Session expired. Please login again.")
            elif response.status_code == 403:
                st.error("Access denied")
            elif response.status_code == 404:
                st.error("Resource not found")
            elif response.status_code == 422:
                error_detail = response.json().get("detail", "Validation error")
                st.error(f"Validation error: {error_detail}")
            else:
                st.error(f"API Error: {e}")
            return None
        except Exception as e:
            st.error(f"Request failed: {e}")
            return None
    
    def login(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user"""
        try:
            response = self.session.post(
                f"{self.base_url}{self.api_version}/auth/login",
                json={"email": email, "password": password},
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Login failed: {e}")
            return None
    
    def register(self, email: str, password: str, name: str, 
                institution_name: Optional[str] = None,
                specialty_preferences: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """Register new user"""
        try:
            data = {
                "email": email,
                "password": password,
                "name": name,
                "specialty_preferences": specialty_preferences or []
            }
            if institution_name:
                data["institution_name"] = institution_name
            
            response = self.session.post(
                f"{self.base_url}{self.api_version}/auth/register",
                json=data,
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Registration failed: {e}")
            return None
    
    def create_session(self, case_id: str, session_type: str = "practice",
                      config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Create new training session"""
        try:
            response = self.session.post(
                f"{self.base_url}{self.api_version}/sessions",
                json={
                    "case_id": case_id,
                    "session_type": session_type,
                    "config": config or {}
                },
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to create session: {e}")
            return None
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session details"""
        try:
            response = self.session.get(
                f"{self.base_url}{self.api_version}/sessions/{session_id}",
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to get session: {e}")
            return None
    
    def list_sessions(self, status_filter: Optional[str] = None,
                     limit: int = 20) -> Optional[List[Dict[str, Any]]]:
        """List user sessions"""
        try:
            params: Dict[str, Union[str, int]] = {"limit": limit}
            if status_filter:
                params["status"] = status_filter
                
            response = self.session.get(
                f"{self.base_url}{self.api_version}/sessions",
                params=params,
                timeout=REQUEST_TIMEOUT
            )
            result = self._handle_response(response)
            return result if isinstance(result, list) else None
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to list sessions: {e}")
            return None
    
    def send_chat_message(self, session_id: str, message: str) -> Optional[Dict[str, Any]]:
        """Send chat message to agents"""
        try:
            response = self.session.post(
                f"{self.base_url}{self.api_version}/sessions/{session_id}/chat",
                json={"message": message},
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to send message: {e}")
            return None
    
    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session state"""
        try:
            response = self.session.get(
                f"{self.base_url}{self.api_version}/sessions/{session_id}/state",
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to get session state: {e}")
            return None
    
    def get_session_score(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session score"""
        try:
            response = self.session.get(
                f"{self.base_url}{self.api_version}/sessions/{session_id}/score",
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to get session score: {e}")
            return None
    
    def complete_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Complete training session"""
        try:
            response = self.session.post(
                f"{self.base_url}{self.api_version}/sessions/{session_id}/complete",
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to complete session: {e}")
            return None
    
    def get_specialties(self) -> Optional[List[Dict[str, Any]]]:
        """Get available specialties"""
        try:
            response = self.session.get(
                f"{self.base_url}{self.api_version}/specialties",
                timeout=REQUEST_TIMEOUT
            )
            result = self._handle_response(response)
            return result if isinstance(result, list) else None
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to get specialties: {e}")
            return None
    
    def get_cases(self, specialty_id: Optional[str] = None) -> Optional[List[Dict[str, Any]]]:
        """Get available cases"""
        try:
            url = f"{self.base_url}{self.api_version}/cases"
            if specialty_id:
                url = f"{self.base_url}{self.api_version}/specialties/{specialty_id}/cases"
                
            response = self.session.get(url, timeout=REQUEST_TIMEOUT)
            result = self._handle_response(response)
            return result if isinstance(result, list) else None
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to get cases: {e}")
            return None
    
    def initialize_agents(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Initialize agents for streaming"""
        try:
            response = self.session.post(
                f"{self.base_url}{self.api_version}/stream/sessions/{session_id}/initialize",
                timeout=REQUEST_TIMEOUT
            )
            return self._handle_response(response)
        except requests.exceptions.RequestException as e:
            st.error(f"Failed to initialize agents: {e}")
            return None