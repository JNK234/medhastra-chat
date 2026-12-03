# ABOUTME: Chat interface for interacting with medical training agents
# ABOUTME: Provides real-time conversation with Patient, Trainer, and Student agents

import streamlit as st
import sys
from pathlib import Path
from datetime import datetime
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.api_client import APIClient
from config import MAX_MESSAGE_LENGTH, MESSAGE_HISTORY_LIMIT

st.set_page_config(page_title="Chat - Medhastra", page_icon="💬", layout="wide")

# Check authentication
if not st.session_state.get("authenticated", False):
    st.error("🔐 Please login first")
    if st.button("Go to Login"):
        st.switch_page("pages/1_🔐_Login.py")
    st.stop()

# Check for active session
if not st.session_state.get("current_session_id"):
    st.error("📚 No active session. Please create or select a session first.")
    if st.button("Go to Sessions"):
        st.switch_page("pages/2_📚_Sessions.py")
    st.stop()

# Initialize API client and chat history
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

def get_agent_avatar(agent_type: str) -> str:
    """Get avatar emoji for different agent types"""
    avatars = {
        "PATIENT": "🤒",
        "TRAINER": "👨‍⚕️",
        "STUDENT": "👩‍🎓",
        "SYSTEM": "🤖",
        "USER": "👤"
    }
    return avatars.get(agent_type.upper(), "💬")

def send_message(message: str):
    """Send message to agents and get response"""
    if not message.strip():
        st.warning("Please enter a message")
        return
    
    # Add user message to history
    st.session_state.chat_history.append({
        "role": "user",
        "content": message,
        "timestamp": datetime.now().isoformat(),
        "agent_type": "USER"
    })
    
    # Send message to backend
    with st.spinner("🤔 Agents are thinking..."):
        response = st.session_state.api_client.send_chat_message(
            st.session_state.current_session_id,
            message
        )
        
        if response:
            # Add agent response to history
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": response.get("agent_response", "No response"),
                "timestamp": response.get("timestamp", datetime.now().isoformat()),
                "agent_type": response.get("agent_type", "TRAINER")
            })
            
            # Update session phase if changed
            if "phase" in response:
                st.session_state.current_phase = response["phase"]

def main():
    st.title("💬 Medical Training Chat")
    
    # Session info header
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.info(f"📝 Session: `{st.session_state.current_session_id[:8]}...`")
    
    with col2:
        # Get session state
        session_state = st.session_state.api_client.get_session_state(
            st.session_state.current_session_id
        )
        if session_state:
            current_phase = session_state.get("current_phase", "Unknown")
            st.info(f"📊 Phase: {current_phase}")
    
    with col3:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()
    
    st.markdown("---")
    
    # Main chat interface
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Chat display area
        chat_container = st.container(height=500)
        
        with chat_container:
            # Load existing messages if needed
            if not st.session_state.chat_history and session_state:
                messages = session_state.get("messages", [])
                for msg in messages[-MESSAGE_HISTORY_LIMIT:]:
                    st.session_state.chat_history.append({
                        "role": "assistant" if msg.get("role") != "student" else "user",
                        "content": msg.get("content", ""),
                        "timestamp": msg.get("timestamp", ""),
                        "agent_type": msg.get("role", "TRAINER").upper()
                    })
            
            # Display chat history
            for message in st.session_state.chat_history:
                role = message["role"]
                content = message["content"]
                agent_type = message.get("agent_type", "USER")
                avatar = get_agent_avatar(agent_type)
                
                if role == "user":
                    with st.chat_message("user", avatar=avatar):
                        st.markdown(content)
                else:
                    with st.chat_message("assistant", avatar=avatar):
                        st.markdown(f"**{agent_type}**: {content}")
        
        # Message input area
        with st.form("chat_form", clear_on_submit=True):
            col1, col2 = st.columns([5, 1])
            
            with col1:
                user_input = st.text_area(
                    "Your message",
                    placeholder="Type your medical question or response...",
                    max_chars=MAX_MESSAGE_LENGTH,
                    height=100,
                    key="message_input"
                )
            
            with col2:
                st.markdown("<br>", unsafe_allow_html=True)
                send_button = st.form_submit_button(
                    "📤 Send",
                    use_container_width=True,
                    type="primary"
                )
            
            if send_button:
                send_message(user_input)
                st.rerun()
    
    with col2:
        # Sidebar with session controls and info
        st.markdown("### 🎮 Session Controls")
        
        # Quick actions
        if st.button("🔄 Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
        
        if st.button("💾 Save Transcript", use_container_width=True):
            # Create transcript
            transcript = "\n\n".join([
                f"[{msg['timestamp']}] {msg.get('agent_type', 'USER')}: {msg['content']}"
                for msg in st.session_state.chat_history
            ])
            st.download_button(
                "📥 Download",
                data=transcript,
                file_name=f"transcript_{st.session_state.current_session_id[:8]}.txt",
                mime="text/plain"
            )
        
        if st.button("✅ Complete Session", use_container_width=True, type="secondary"):
            with st.spinner("Completing session..."):
                response = st.session_state.api_client.complete_session(
                    st.session_state.current_session_id
                )
                if response:
                    st.success("Session completed!")
                    st.balloons()
                    time.sleep(2)
                    st.switch_page("pages/4_📊_Progress.py")
        
        st.markdown("---")
        
        # Session info
        st.markdown("### 📊 Session Info")
        
        if session_state:
            phase_progress = session_state.get("phase_progress", {})
            
            # Progress metrics
            st.metric(
                "Messages Exchanged",
                len(st.session_state.chat_history)
            )
            
            if phase_progress:
                st.metric(
                    "Phase Progress",
                    f"{phase_progress.get('completed_items', 0)}/{phase_progress.get('total_items', 0)}"
                )
        
        st.markdown("---")
        
        # Hints section
        st.markdown("### 💡 Hints & Tips")
        
        with st.expander("Phase Guidelines"):
            st.markdown("""
            **History Collection:**
            - Gather patient history
            - Ask relevant questions
            - Document symptoms
            
            **Physical Examination:**
            - Perform appropriate exams
            - Note findings
            - Be systematic
            
            **Differential Diagnosis:**
            - List possible diagnoses
            - Explain reasoning
            - Prioritize likelihood
            
            **Treatment Planning:**
            - Propose treatment options
            - Discuss with patient
            - Consider contraindications
            """)
        
        with st.expander("Example Questions"):
            st.markdown("""
            - "What brings you in today?"
            - "How long have you had these symptoms?"
            - "Can you describe the pain?"
            - "Have you taken any medications?"
            - "Any relevant medical history?"
            """)

if __name__ == "__main__":
    main()