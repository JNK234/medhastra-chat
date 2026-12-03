# ABOUTME: Progress tracking page for viewing training performance and scores
# ABOUTME: Displays session metrics, phase progress, and performance reports

import streamlit as st
import sys
from pathlib import Path
import plotly.graph_objects as go
import plotly.express as px

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.api_client import APIClient

st.set_page_config(page_title="Progress - Medhastra", page_icon="📊", layout="wide")

# Check authentication
if not st.session_state.get("authenticated", False):
    st.error("🔐 Please login first")
    if st.button("Go to Login"):
        st.switch_page("pages/1_🔐_Login.py")
    st.stop()

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

def create_score_gauge(score: float, title: str) -> go.Figure:
    """Create a gauge chart for displaying scores"""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': title},
        gauge={
            'axis': {'range': [None, 100]},
            'bar': {'color': "darkblue"},
            'steps': [
                {'range': [0, 50], 'color': "lightgray"},
                {'range': [50, 80], 'color': "gray"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': 70
            }
        }
    ))
    
    fig.update_layout(height=250)
    return fig

def create_phase_progress_chart(phase_scores: dict) -> go.Figure:
    """Create a bar chart for phase-wise scores"""
    phases = list(phase_scores.keys())
    scores = list(phase_scores.values())
    
    fig = px.bar(
        x=phases,
        y=scores,
        labels={'x': 'Training Phase', 'y': 'Score (%)'},
        title='Phase-wise Performance',
        color=scores,
        color_continuous_scale='viridis'
    )
    
    fig.update_layout(height=300)
    return fig

def main():
    st.title("📊 Training Progress")
    
    # Check for active session
    if not st.session_state.get("current_session_id"):
        st.warning("📚 Select a session to view progress")
        
        # List available sessions for selection
        sessions = st.session_state.api_client.list_sessions() or []
        
        if sessions:
            session_options = {
                f"{s['id'][:8]}... - {'Active' if not s.get('is_completed') else 'Completed'}": s['id']
                for s in sessions
            }
            
            selected = st.selectbox(
                "Select a session to view progress",
                options=list(session_options.keys())
            )
            
            if selected:
                st.session_state.current_session_id = session_options[selected]
                st.rerun()
        else:
            st.info("No sessions available. Create a new session first.")
            if st.button("Go to Sessions"):
                st.switch_page("pages/2_📚_Sessions.py")
        return
    
    # Get session details
    session_id = st.session_state.current_session_id
    session_details = st.session_state.api_client.get_session(session_id)
    
    if not session_details:
        st.error("Failed to load session details")
        return
    
    # Header with session info
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.info(f"📝 Session: `{session_id[:8]}...`")
    
    with col2:
        status = "✅ Completed" if session_details.get("is_completed") else "🟢 Active"
        st.info(f"Status: {status}")
    
    with col3:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()
    
    st.markdown("---")
    
    # Main progress display
    tab1, tab2, tab3 = st.tabs(["Overall Progress", "Phase Details", "Performance Report"])
    
    with tab1:
        st.markdown("### Overall Training Progress")
        
        # Get session score
        score_data = st.session_state.api_client.get_session_score(session_id) or {}
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            overall_score = score_data.get("overall_score", 0)
            st.metric("Overall Score", f"{overall_score}%")
        
        with col2:
            completed_phases = score_data.get("completed_phases", 0)
            total_phases = score_data.get("total_phases", 4)
            st.metric("Phases Completed", f"{completed_phases}/{total_phases}")
        
        with col3:
            # Calculate average phase score
            phase_scores = score_data.get("phase_scores", {})
            avg_score = sum(phase_scores.values()) / len(phase_scores) if phase_scores else 0
            st.metric("Average Phase Score", f"{avg_score:.1f}%")
        
        with col4:
            # Estimate time spent (mock data for now)
            st.metric("Time Spent", "45 mins")
        
        st.markdown("---")
        
        # Score gauge
        if overall_score > 0:
            col1, col2 = st.columns(2)
            
            with col1:
                fig = create_score_gauge(overall_score, "Overall Performance")
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Phase progress chart
                if phase_scores:
                    fig = create_phase_progress_chart(phase_scores)
                    st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("### Phase-wise Details")
        
        # Get session state for detailed phase info
        session_state = st.session_state.api_client.get_session_state(session_id) or {}
        phase_progress = session_state.get("phase_progress", {})
        
        # Define phases
        phases = [
            ("History Collection", "HISTORY_COLLECTION", "🔍"),
            ("Physical Examination", "PHYSICAL_EXAMINATION", "🩺"),
            ("Differential Diagnosis", "DIFFERENTIAL_DIAGNOSIS", "🧪"),
            ("Treatment Planning", "TREATMENT_PLANNING", "💊")
        ]
        
        for phase_name, phase_key, emoji in phases:
            with st.expander(f"{emoji} {phase_name}"):
                phase_data = phase_progress.get(phase_key.lower(), {})
                phase_score = score_data.get("phase_scores", {}).get(phase_key, 0)
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Score", f"{phase_score}%")
                
                with col2:
                    completed_items = phase_data.get("completed_items", 0)
                    total_items = phase_data.get("total_items", 0)
                    st.metric("Items Completed", f"{completed_items}/{total_items}")
                
                with col3:
                    status = "✅ Complete" if phase_score >= 70 else "🔄 In Progress"
                    st.metric("Status", status)
                
                # Phase-specific feedback
                if phase_data.get("feedback"):
                    st.markdown("**Feedback:**")
                    st.info(phase_data["feedback"])
                
                # Key actions taken
                if phase_data.get("key_actions"):
                    st.markdown("**Key Actions:**")
                    for action in phase_data["key_actions"]:
                        st.markdown(f"- {action}")
    
    with tab3:
        st.markdown("### Performance Report")
        
        if session_details.get("is_completed"):
            st.success("✅ Session Completed Successfully!")
            
            # Performance summary
            st.markdown("#### Performance Summary")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Strengths:**")
                strengths = [
                    "Thorough history collection",
                    "Systematic examination approach",
                    "Good differential diagnosis reasoning"
                ]
                for strength in strengths:
                    st.markdown(f"✅ {strength}")
            
            with col2:
                st.markdown("**Areas for Improvement:**")
                improvements = [
                    "Consider more specific follow-up questions",
                    "Include additional diagnostic tests",
                    "Expand treatment options discussion"
                ]
                for improvement in improvements:
                    st.markdown(f"📈 {improvement}")
            
            st.markdown("---")
            
            # Recommendations
            st.markdown("#### Recommendations for Next Session")
            st.info("""
            Based on your performance, we recommend:
            1. Practice cases in **Emergency Medicine** to improve time management
            2. Focus on **differential diagnosis** skills in complex cases
            3. Review guidelines for **treatment planning** in chronic conditions
            """)
            
            # Download report button
            if st.button("📥 Download Full Report", use_container_width=True):
                report_text = f"""
                MEDHASTRA TRAINING REPORT
                ========================
                Session ID: {session_id}
                Date: {session_details.get('completed_at', 'N/A')}
                Overall Score: {overall_score}%
                
                Phase Scores:
                {chr(10).join([f"- {k}: {v}%" for k, v in phase_scores.items()])}
                
                Strengths:
                - Thorough history collection
                - Systematic examination approach
                - Good differential diagnosis reasoning
                
                Areas for Improvement:
                - Consider more specific follow-up questions
                - Include additional diagnostic tests
                - Expand treatment options discussion
                """
                
                st.download_button(
                    "Download",
                    data=report_text,
                    file_name=f"report_{session_id[:8]}.txt",
                    mime="text/plain"
                )
        else:
            st.info("Complete the session to generate a full performance report")
            
            if st.button("Continue Session", use_container_width=True):
                st.switch_page("pages/3_💬_Chat.py")

if __name__ == "__main__":
    main()