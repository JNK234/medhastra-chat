# ABOUTME: Login page for Medhastra Streamlit testing interface
# ABOUTME: Handles user authentication and registration with the backend

import streamlit as st
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import TEST_MODE, TEST_EMAIL, TEST_PASSWORD
from utils.api_client import APIClient

st.set_page_config(page_title="Login - Medhastra", page_icon="🔐", layout="centered")

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

def handle_login(email: str, password: str):
    """Handle user login"""
    with st.spinner("Authenticating..."):
        response = st.session_state.api_client.login(email, password)
        
        if response:
            # Store authentication data
            st.session_state.authenticated = True
            st.session_state.access_token = response.get("access_token")
            st.session_state.user_info = response.get("user", {})
            
            # Set auth token for future requests
            st.session_state.api_client.set_auth_token(st.session_state.access_token)
            
            st.success(f"✅ Welcome back, {response.get('user', {}).get('email', 'User')}!")
            st.balloons()
            
            # Redirect to main app
            st.info("Redirecting to dashboard...")
            st.switch_page("app.py")
        else:
            st.error("❌ Login failed. Please check your credentials.")

def handle_registration(email: str, password: str, name: str, institution: str, specialties: list):
    """Handle new user registration"""
    with st.spinner("Creating account..."):
        response = st.session_state.api_client.register(
            email=email,
            password=password,
            name=name,
            institution_name=institution if institution else None,
            specialty_preferences=specialties
        )
        
        if response:
            st.success("✅ Account created successfully! Please login.")
            return True
        else:
            st.error("❌ Registration failed. Please try again.")
            return False

def main():
    st.title("🔐 Authentication")
    
    if st.session_state.get("authenticated", False):
        st.success(f"✅ Already logged in as: {st.session_state.user_info.get('email', 'User')}")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🏠 Go to Dashboard", use_container_width=True):
                st.switch_page("app.py")
        with col2:
            if st.button("🚪 Logout", use_container_width=True):
                st.session_state.clear()
                st.rerun()
        return
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.markdown("### Login to Your Account")
        
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="student.medical@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            
            col1, col2 = st.columns(2)
            with col1:
                submit = st.form_submit_button("🔐 Login", use_container_width=True, type="primary")
            with col2:
                test_login = st.form_submit_button("🧪 Test Login", use_container_width=True)
            
            if submit:
                if not email or not password:
                    st.error("Please enter both email and password")
                else:
                    handle_login(email, password)
            
            if test_login:
                if TEST_MODE:
                    handle_login(TEST_EMAIL, TEST_PASSWORD)
                else:
                    st.info("Test login is only available in development mode")
        
        with st.expander("ℹ️ Login Help"):
            st.markdown("""
            **For Testing:**
            - Email: `test@example.com`
            - Password: `Fake-Pw-2`
            
            **Requirements:**
            - Valid email address
            - Password (minimum 8 characters)
            """)
    
    with tab2:
        st.markdown("### Create New Account")
        
        with st.form("register_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                name = st.text_input("Full Name", placeholder="Dr. Jane Smith")
                email = st.text_input("Email", placeholder="student.medical@example.com")
            
            with col2:
                password = st.text_input("Password", type="password", placeholder="••••••••")
                confirm_password = st.text_input("Confirm Password", type="password", placeholder="••••••••")
            
            institution = st.text_input("Institution (Optional)", placeholder="Harvard Medical School")
            
            # Medical specialties
            specialties = st.multiselect(
                "Specialty Preferences (Optional)",
                ["Cardiology", "Emergency Medicine", "Internal Medicine", "Pediatrics", 
                 "Surgery", "Psychiatry", "Obstetrics", "Neurology"],
                help="Select your areas of interest"
            )
            
            submit = st.form_submit_button("📝 Create Account", use_container_width=True, type="primary")
            
            if submit:
                # Validation
                errors = []
                if not name or not email or not password:
                    errors.append("All required fields must be filled")
                if password != confirm_password:
                    errors.append("Passwords do not match")
                if len(password) < 8:
                    errors.append("Password must be at least 8 characters")
                
                if errors:
                    for error in errors:
                        st.error(f"❌ {error}")
                else:
                    if handle_registration(email, password, name, institution, specialties):
                        st.info("Please login with your new credentials")
        
        with st.expander("ℹ️ Registration Requirements"):
            st.markdown("""
            **Password Requirements:**
            - Minimum 8 characters
            - Must contain uppercase and lowercase letters
            - Must contain at least one number
            
            **Optional Information:**
            - Institution name helps personalize your experience
            - Specialty preferences guide case recommendations
            """)

if __name__ == "__main__":
    main()