import streamlit as st
import requests
import json
from datetime import datetime
import pandas as pd

# Configure page
st.set_page_config(
    page_title="Payroll Automation System",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f4e79;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f4e79;
    }
    .success-message {
        background-color: #d4edda;
        color: #155724;
        padding: 0.75rem;
        border-radius: 0.25rem;
        border: 1px solid #c3e6cb;
    }
    .error-message {
        background-color: #f8d7da;
        color: #721c24;
        padding: 0.75rem;
        border-radius: 0.25rem;
        border: 1px solid #f5c6cb;
    }
    .warning-message {
        background-color: #fff3cd;
        color: #856404;
        padding: 0.75rem;
        border-radius: 0.25rem;
        border: 1px solid #ffeaa7;
    }
</style>
""", unsafe_allow_html=True)

# API Configuration
API_BASE_URL = "http://localhost:8000"


class APIError(Exception):
    """Custom exception for API errors"""
    pass


def make_api_request(endpoint: str, method: str = "GET", data: dict = None, auth_token: str = None):
    """Make API request with error handling"""
    url = f"{API_BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data, timeout=10)
        elif method == "PUT":
            response = requests.put(url, headers=headers, json=data, timeout=10)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, timeout=10)
        else:
            raise APIError(f"Unsupported HTTP method: {method}")
        
        response.raise_for_status()
        return response.json()
        
    except requests.exceptions.RequestException as e:
        error_msg = f"API request failed: {str(e)}"
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_data = e.response.json()
                if 'detail' in error_data:
                    error_msg = error_data['detail']
            except:
                pass
        raise APIError(error_msg)


def initialize_session_state():
    """Initialize session state variables"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user_info' not in st.session_state:
        st.session_state.user_info = None
    if 'temp_token' not in st.session_state:
        st.session_state.temp_token = None
    if 'auth_token' not in st.session_state:
        st.session_state.auth_token = None


def login_page():
    """Display login page"""
    st.markdown('<h1 class="main-header">💰 Payroll Automation System</h1>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.subheader("🔐 Admin Login")
        
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            
            submit_button = st.form_submit_button("Login", use_container_width=True)
            
            if submit_button:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    try:
                        # Attempt login
                        login_data = {
                            "username": username,
                            "password": password
                        }
                        
                        response = make_api_request("/api/auth/login", "POST", login_data)
                        
                        if response.get("requires_2fa"):
                            st.session_state.temp_token = response.get("temp_token")
                            st.session_state.username = username
                            st.success("✅ Login successful! Please enter your 2FA code.")
                            st.rerun()
                        else:
                            # No 2FA required — store access token and mark authenticated
                            st.session_state.auth_token = response.get("access_token")
                            st.session_state.authenticated = True
                            st.session_state.user_info = {"username": username}
                            st.rerun()
                            
                    except APIError as e:
                        st.error(f"❌ Login failed: {e}")
                    except Exception as e:
                        st.error(f"❌ An unexpected error occurred: {e}")
        
        # 2FA Verification (if temp token exists)
        if hasattr(st.session_state, 'temp_token') and st.session_state.temp_token:
            st.markdown("---")
            st.subheader("📱 Two-Factor Authentication")
            
            with st.form("2fa_form"):
                totp_code = st.text_input("2FA Code", placeholder="Enter 6-digit code from Google Authenticator")
                
                verify_button = st.form_submit_button("Verify 2FA", use_container_width=True)
                
                if verify_button:
                    if not totp_code:
                        st.error("Please enter the 2FA code")
                    else:
                        try:
                            verify_data = {
                                "temp_token": st.session_state.temp_token,
                                "totp_code": totp_code
                            }
                            
                            response = make_api_request("/api/auth/verify-2fa", "POST", verify_data)
                            
                            # Store access token
                            st.session_state.auth_token = response.get("access_token")
                            st.session_state.authenticated = True
                            st.session_state.user_info = {"username": st.session_state.username}
                            st.session_state.temp_token = None
                            
                            st.success("✅ 2FA verification successful!")
                            st.rerun()
                            
                        except APIError as e:
                            st.error(f"❌ 2FA verification failed: {e}")
                        except Exception as e:
                            st.error(f"❌ An unexpected error occurred: {e}")
        
        # Setup Instructions
        with st.expander("🔧 First Time Setup Instructions"):
            st.markdown("""
            **New Admin Setup:**
            
            1. **Database Setup:**
               ```bash
               python scripts/setup_db.py init
               ```
            
            2. **Create Admin User:**
               ```bash
               python scripts/create_user.py --username admin1 --email admin1@company.com
               python scripts/create_user.py --username admin2 --email admin2@company.com
               ```
            
            3. **Start Backend Server:**
               ```bash
               uvicorn backend.main:app --reload --port 8000
               ```
            
            4. **Configure Paystack:**
               - Copy `.env.example` to `.env`
               - Add your Paystack API keys
               - Update database URL if needed
            
            5. **Install Dependencies:**
               ```bash
               pip install -r requirements.txt
               ```
            """)


def logout():
    """Handle logout"""
    try:
        if hasattr(st.session_state, 'auth_token') and st.session_state.auth_token:
            make_api_request("/api/auth/logout", "POST", auth_token=st.session_state.auth_token)
    except:
        pass  # Ignore logout errors
    
    # Clear session state
    st.session_state.authenticated = False
    st.session_state.user_info = None
    st.session_state.temp_token = None
    st.session_state.auth_token = None
    st.session_state.username = None
    st.rerun()


def get_api_headers():
    """Get API headers with authentication"""
    headers = {}
    if hasattr(st.session_state, 'auth_token') and st.session_state.auth_token:
        headers["Authorization"] = f"Bearer {st.session_state.auth_token}"
    return headers


def main_dashboard():
    """Main application dashboard"""
    # Header
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown('<h1 class="main-header">💰 Payroll Dashboard</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown("### 👤 User Account")
        if hasattr(st.session_state, 'user_info'):
            st.write(f"**Username:** {st.session_state.user_info.get('username', 'Unknown')}")
        
        st.markdown("---")
        
        # Navigation
        st.markdown("### 📋 Navigation")
        page = st.radio("Select Page", ["💰 Balance Dashboard", "👥 Worker Management"])
        
        st.markdown("---")
        
        # Quick Actions
        st.markdown("### ⚡ Quick Actions")
        if st.button("🔄 Refresh Data", use_container_width=True):
            st.rerun()
        
        st.markdown("---")
        
        # Logout
        if st.button("🚪 Logout", use_container_width=True):
            logout()
    
    # Load selected page
    if page == "💰 Balance Dashboard":
        from frontend.pages.balance import balance_page
        balance_page()
    elif page == "👥 Worker Management":
        from frontend.pages.edit_salaries import worker_management_page
import utils.transport
import utils.session
        worker_management_page()


def main():
    """Main application entry point"""
    initialize_session_state()
    
    # Check if backend is running
    try:
        make_api_request("/health")
    except:
        st.error("❌ Backend server is not running. Please start it first with:")
        st.code("uvicorn backend.main:app --reload --port 8000")
        st.stop()
    
    # Show appropriate page based on authentication status
    if not st.session_state.authenticated:
        login_page()
    else:
        main_dashboard()


if __name__ == "__main__":
    main()
