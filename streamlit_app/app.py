# ABOUTME: Main Streamlit application for testing Medhastra medical training
# ABOUTME: Provides interface for authentication, session management, and agent chat

import streamlit as st
import sys
from pathlib import Path

# Add current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import PAGE_TITLE, PAGE_ICON, SIDEBAR_STATE
from utils.api_client import APIClient

# Page configuration
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
    initial_sidebar_state=SIDEBAR_STATE
)

# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.access_token = None
    st.session_state.user_info = None
    st.session_state.current_session_id = None
    st.session_state.api_client = APIClient()

def main():
    st.title(f"{PAGE_ICON} Medhastra Medical Training Test Interface")
    st.markdown("### Test the core functionality of medical training agents")
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        
        if not st.session_state.authenticated:
            st.warning("⚠️ Please login first")
            st.markdown("---")
            st.markdown("### Quick Links")
            st.markdown("- 🔐 **Login** - Authenticate with backend")
            st.markdown("- 📚 **Sessions** - Manage training sessions")
            st.markdown("- 💬 **Chat** - Interact with agents")
            st.markdown("- 📊 **Progress** - Track performance")
        else:
            st.success(f"✅ Logged in as: **{st.session_state.user_info.get('email', 'User')}**")
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.clear()
                st.rerun()
            
            st.markdown("---")
            st.markdown("### Current Session")
            if st.session_state.current_session_id:
                st.info(f"📝 Session: `{st.session_state.current_session_id[:8]}...`")
            else:
                st.info("📝 No active session")
        
        st.markdown("---")
        st.markdown("### System Status")
        
        # Check backend connection
        try:
            import requests
            response = requests.get(f"{st.session_state.api_client.base_url}/health", timeout=2)
            if response.status_code == 200:
                st.success("✅ Backend: Online")
            else:
                st.error("❌ Backend: Error")
        except:
            st.error("❌ Backend: Offline")
    
    # Main content area
    if not st.session_state.authenticated:
        st.markdown("## 🔐 Authentication Required")
        st.info("Please navigate to the **Login** page in the sidebar to authenticate.")
        
        with st.expander("ℹ️ About This Interface"):
            st.markdown("""
            This Streamlit application provides a testing interface for the Medhastra medical training system.
            
            **Features:**
            - 🔐 **Authentication**: Login with your credentials
            - 📚 **Session Management**: Create and manage training sessions
            - 💬 **Agent Chat**: Interactive conversations with medical training agents
            - 📊 **Progress Tracking**: Monitor your training progress and scores
            - 🔄 **Real-time Streaming**: Live agent responses via SSE
            
            **Getting Started:**
            1. Navigate to the Login page
            2. Enter your credentials (or use test credentials in development)
            3. Create a new training session
            4. Start chatting with the medical training agents
            """)
    else:
        # Dashboard for authenticated users
        st.markdown("## 📊 Dashboard")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Active Sessions", "0", help="Number of active training sessions")
        
        with col2:
            st.metric("Completed", "0", help="Number of completed sessions")
        
        with col3:
            st.metric("Average Score", "N/A", help="Your average training score")
        
        with col4:
            st.metric("Time Spent", "0h", help="Total training time")
        
        st.markdown("---")
        
        # Quick Actions
        st.markdown("### ⚡ Quick Actions")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("➕ New Session", use_container_width=True, type="primary"):
                st.info("Navigate to the Sessions page to create a new training session")
        
        with col2:
            if st.button("💬 Continue Chat", use_container_width=True, 
                        disabled=not st.session_state.current_session_id):
                st.info("Navigate to the Chat page to continue your conversation")
        
        with col3:
            if st.button("📊 View Progress", use_container_width=True,
                        disabled=not st.session_state.current_session_id):
                st.info("Navigate to the Progress page to view your performance")
        
        # Recent Activity
        st.markdown("---")
        st.markdown("### 📜 Recent Activity")
        st.info("No recent activity to display. Create a new session to get started!")

if __name__ == "__main__":
    main()