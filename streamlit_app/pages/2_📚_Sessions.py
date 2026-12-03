# ABOUTME: Session management page for creating and viewing training sessions
# ABOUTME: Allows users to create new sessions and manage existing ones

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.api_client import APIClient

st.set_page_config(page_title="Sessions - Medhastra", page_icon="📚", layout="wide")

# Check authentication
if not st.session_state.get("authenticated", False):
    st.error("🔐 Please login first")
    if st.button("Go to Login"):
        st.switch_page("pages/1_🔐_Login.py")
    st.stop()

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

def create_new_session(case_id: str, session_type: str, config: dict):
    """Create a new training session"""
    with st.spinner("Creating session..."):
        response = st.session_state.api_client.create_session(
            case_id=case_id,
            session_type=session_type,
            config=config
        )
        
        if response:
            st.session_state.current_session_id = response.get("id")
            st.success(f"✅ Session created: {response.get('id')}")
            
            # Initialize agents for the session
            init_response = st.session_state.api_client.initialize_agents(response.get("id"))
            if init_response:
                st.success("✅ Agents initialized successfully")
            
            return response
        else:
            st.error("❌ Failed to create session")
            return None

def main():
    st.title("📚 Training Sessions")
    
    tab1, tab2, tab3 = st.tabs(["Create New Session", "Active Sessions", "Session History"])
    
    with tab1:
        st.markdown("### Create New Training Session")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Get specialties
            specialties = st.session_state.api_client.get_specialties() or []
            
            if specialties:
                specialty_options = {s['name']: s['id'] for s in specialties}
                selected_specialty = st.selectbox(
                    "Select Medical Specialty",
                    options=list(specialty_options.keys()),
                    help="Choose a medical specialty for your training"
                )
                specialty_id = specialty_options[selected_specialty] if selected_specialty else None
            else:
                st.warning("No specialties available. Using default cases.")
                specialty_id = None
            
            # Get cases for selected specialty
            cases = st.session_state.api_client.get_cases(specialty_id) or []
            
            if cases:
                case_options = {f"{c['title']} - {c.get('difficulty', 'Medium')}": c['id'] 
                              for c in cases}
                selected_case = st.selectbox(
                    "Select Training Case",
                    options=list(case_options.keys()),
                    help="Choose a medical case to practice"
                )
                case_id = case_options[selected_case] if selected_case else None
            else:
                # Use a default case ID for testing
                st.info("Using default test case")
                case_id = "00000000-0000-0000-0000-000000000001"
        
        with col2:
            session_type = st.selectbox(
                "Session Type",
                ["practice", "assessment", "tutorial"],
                help="Choose the type of training session"
            )
            
            st.markdown("#### Session Configuration")
            
            time_limit = st.slider(
                "Time Limit (minutes)",
                min_value=15,
                max_value=120,
                value=60,
                step=15,
                help="Maximum time for the session"
            )
            
            hints_enabled = st.checkbox("Enable Hints", value=True)
            auto_feedback = st.checkbox("Auto Feedback", value=True)
            
            config = {
                "time_limit_minutes": time_limit,
                "hints_enabled": hints_enabled,
                "auto_feedback": auto_feedback
            }
        
        st.markdown("---")
        
        if st.button("🚀 Start New Session", use_container_width=True, type="primary"):
            if case_id:
                session = create_new_session(case_id, session_type, config)
                if session:
                    st.info("Navigate to the Chat page to start your training")
                    if st.button("💬 Go to Chat"):
                        st.switch_page("pages/3_💬_Chat.py")
            else:
                st.error("Please select a case first")
    
    with tab2:
        st.markdown("### Active Training Sessions")
        
        # Get user's sessions
        sessions = st.session_state.api_client.list_sessions(status_filter="active") or []
        
        if sessions:
            for session in sessions:
                with st.expander(f"Session: {session['id'][:8]}... | Phase: {session.get('current_phase', 'Unknown')}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.write(f"**Case ID:** {session.get('case_id', 'N/A')}")
                        st.write(f"**Started:** {session.get('started_at', 'N/A')}")
                    
                    with col2:
                        st.write(f"**Phase:** {session.get('current_phase', 'N/A')}")
                        st.write(f"**Status:** {'🟢 Active' if not session.get('is_completed') else '✅ Completed'}")
                    
                    with col3:
                        if st.button(f"Continue", key=f"continue_{session['id']}"):
                            st.session_state.current_session_id = session['id']
                            st.switch_page("pages/3_💬_Chat.py")
                        
                        if st.button(f"View Details", key=f"details_{session['id']}"):
                            session_details = st.session_state.api_client.get_session(session['id'])
                            if session_details:
                                st.json(session_details)
        else:
            st.info("No active sessions. Create a new session to get started!")
    
    with tab3:
        st.markdown("### Session History")
        
        # Get all user sessions
        all_sessions = st.session_state.api_client.list_sessions(limit=50) or []
        
        if all_sessions:
            # Filter completed sessions
            completed_sessions = [s for s in all_sessions if s.get('is_completed', False)]
            
            if completed_sessions:
                for session in completed_sessions:
                    with st.expander(f"Session: {session['id'][:8]}... | Completed: {session.get('completed_at', 'N/A')}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Case ID:** {session.get('case_id', 'N/A')}")
                            st.write(f"**Duration:** {session.get('duration', 'N/A')}")
                        
                        with col2:
                            # Get session score
                            score = st.session_state.api_client.get_session_score(session['id'])
                            if score:
                                st.metric("Overall Score", f"{score.get('overall_score', 0)}%")
                        
                        if st.button(f"View Report", key=f"report_{session['id']}"):
                            st.info("Performance reports coming soon!")
            else:
                st.info("No completed sessions yet")
        else:
            st.info("No session history available")

if __name__ == "__main__":
    main()