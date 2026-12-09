
import os
import sqlite3
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

# Load local environment variables
load_dotenv(BASE_DIR / ".env", override=False)

# Load Streamlit Cloud Secrets
for secret_name in (
    "ADMIN_USERNAME",
    "ADMIN_PASSWORD",
    "DATABASE_PATH",
):
    try:
        secret_value = st.secrets.get(secret_name)
        if secret_value:
            os.environ[secret_name] = str(secret_value)
    except Exception:
        pass

# Import database only after loading configuration
from database import (
    DATABASE_PATH,
    initialize_database,
    create_user,
    register_user,
    authenticate_user,
    hash_password,
)

# Configuration
LOGO_PATH = BASE_DIR / "assets" / "logo.png"


# =====================================================
# VOXCRIPT THEME
# =====================================================

def authentication_theme():

    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(
                    circle at 10% 5%,
                    rgba(59,130,246,.18),
                    transparent 30%
                ),
                linear-gradient(
                    135deg,
                    #DBEAFE,
                    #FFFFFF 55%,
                    #BFDBFE
                );
            color: #172554;
        }

        .block-container {
            padding-top: 2rem;
            max-width: 1100px;
        }

        .auth-brand {
            text-align: center;
            font-size: 3.2rem;
            font-weight: 900;
            letter-spacing: -2px;
            color: #1D4ED8;
            margin-bottom: 5px;
        }

        .auth-subtitle {
            text-align: center;
            color: #475569 !important;
            margin-bottom: 25px;
            font-size: 1rem;
        }

        .stTextInput input {
            color: #172554 !important;
            background-color: #FFFFFF !important;
            -webkit-text-fill-color: #172554 !important;
            border: 1px solid #93C5FD !important;
            border-radius: 10px !important;
            caret-color: #1D4ED8 !important;
        }

        .stTextInput input::placeholder {
            color: #64748B !important;
            -webkit-text-fill-color: #64748B !important;
            opacity: 1 !important;
        }

        .stTextInput label {
            color: #1E3A8A !important;
            font-weight: 650 !important;
        }

        .stButton button,
        .stFormSubmitButton button {
            background: linear-gradient(
                100deg,
                #1D4ED8,
                #3B82F6
            ) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            min-height: 42px;
            transition: all .2s ease;
        }

        .stButton button:hover,
        .stFormSubmitButton button:hover {
            background: #1E40AF !important;
            transform: translateY(-2px);
            box-shadow: 0 6px 18px rgba(37,99,235,.2);
        }

        .stTabs [data-baseweb="tab"] {
            color: #1E3A8A !important;
            font-weight: 700 !important;
        }

        .stTabs [aria-selected="true"] {
            color: #1D4ED8 !important;
            border-bottom-color: #2563EB !important;
        }

        .login-error {
            color: #DC2626 !important;
            font-size: 13px;
            font-weight: 600;
            margin-top: 8px;
            padding-left: 3px;
        }

        .login-success {
            color: #15803D !important;
            font-size: 13px;
            font-weight: 600;
            margin-top: 8px;
        }

        </style>
        """,
        unsafe_allow_html=True
    )


# =====================================================
# ADMIN INITIALIZATION
# =====================================================

def setup_authentication():

    initialize_database()

    admin_username = os.getenv(
        "ADMIN_USERNAME", ""
    ).strip()

    admin_password = os.getenv(
        "ADMIN_PASSWORD", ""
    )

    if not admin_username or not admin_password:
        print(
            "VOXCRIPT: ADMIN_USERNAME or ADMIN_PASSWORD "
            "is missing from .env"
        )
        return

    if len(admin_password) < 8:
        print(
            "VOXCRIPT: Admin password must contain "
            "at least 8 characters."
        )
        return

    # Create account if it does not exist.
    create_user(
        admin_username,
        admin_password,
        role="admin"
    )

    # Hash and salt must be stored separately.
    salt, password_hash = hash_password(admin_password)

    connection = sqlite3.connect(
        str(DATABASE_PATH),
        timeout=30
    )

    try:
        cursor = connection.execute(
            """
            UPDATE users
            SET password_hash = ?,
                salt = ?,
                role = 'admin',
                active = 1
            WHERE LOWER(username) = LOWER(?)
            """,
            (
                password_hash,
                salt,
                admin_username
            )
        )

        connection.commit()

        if cursor.rowcount == 0:
            print(
                "VOXCRIPT: Could not initialize admin account. "
                "Check database configuration."
            )

    except sqlite3.Error as error:
        connection.rollback()
        print(f"VOXCRIPT database error: {error}")
        raise

    finally:
        connection.close()

    print("VOXCRIPT: Administrator account initialized.")


# =====================================================
# LOGIN PAGE
# =====================================================

def login_page():

    authentication_theme()

    # Logo
    if LOGO_PATH.is_file():

        logo_col1, logo_col2, logo_col3 = st.columns(
            [1, 2, 1]
        )

        with logo_col2:
            st.image(
                str(LOGO_PATH),
                width=190
            )

    else:

        st.markdown(
            '<div class="auth-brand">VOXCRIPT</div>',
            unsafe_allow_html=True
        )

        st.caption(
            "Logo not found: assets/logo.png"
        )

    st.markdown(
        """
        <div class="auth-subtitle">
            Multilingual Voice Intelligence Platform
        </div>
        """,
        unsafe_allow_html=True
    )

    left, center, right = st.columns([1, 2, 1])

    with center:

        login_tab, register_tab = st.tabs(
            ["Login", "Create Account"]
        )

        # ---------------------------------------------
        # LOGIN
        # ---------------------------------------------

        with login_tab:

            st.subheader("Welcome Back")

            st.write(
                "Sign in to your VOXCRIPT workspace."
            )

            with st.form("voxcript_login_form"):

                username = st.text_input(
                    "Username",
                    placeholder="Enter your username",
                    key="login_username"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    key="login_password"
                )

                submitted = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

            if submitted:

                if not username.strip() or not password:

                    st.markdown(
                        '<div class="login-error">'
                        'Please enter your username and password.'
                        '</div>',
                        unsafe_allow_html=True
                    )

                else:

                    user = authenticate_user(
                        username.strip(),
                        password
                    )

                    if user:

                        st.session_state["authenticated"] = True

                        st.session_state["user"] = dict(user)

                        st.session_state.pop(
                            "auth_error",
                            None
                        )

                        st.rerun()

                    else:

                        # Small inline message, not a large alert box.
                        st.markdown(
                            '<div class="login-error">'
                            'Incorrect username or password, '
                            'or your account is awaiting approval.'
                            '</div>',
                            unsafe_allow_html=True
                        )

        # ---------------------------------------------
        # REGISTRATION
        # ---------------------------------------------

        with register_tab:

            st.subheader("Create Your Account")

            st.write(
                "Register with your email address or phone number."
            )

            st.caption(
                "Your account requires administrator approval."
            )

            with st.form("voxcript_register_form"):

                new_username = st.text_input(
                    "Username",
                    placeholder="Choose a username",
                    key="register_username"
                )

                contact = st.text_input(
                    "Email Address or Phone Number",
                    placeholder="name@example.com or +919876543210",
                    key="register_contact"
                )

                new_password = st.text_input(
                    "Create Password",
                    type="password",
                    placeholder="Minimum 8 characters",
                    key="register_password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Re-enter your password",
                    key="register_confirm_password"
                )

                register_submitted = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

            if register_submitted:

                if not new_username.strip():

                    st.error("Username is required.")

                elif not contact.strip():

                    st.error("Email or phone number is required.")

                elif len(new_password) < 8:

                    st.error(
                        "Password must contain at least 8 characters."
                    )

                elif new_password != confirm_password:

                    st.error("Passwords do not match.")

                else:

                    success, message = register_user(
                        new_username.strip(),
                        new_password,
                        contact.strip()
                    )

                    if success:

                        st.success(message)

                        st.caption(
                            "Wait for administrator approval "
                            "before logging in."
                        )

                    else:

                        st.error(message)


# =====================================================
# LOGOUT
# =====================================================

def logout():

    keys_to_clear = [
        "authenticated",
        "user",
        "history_search",
        "selected_page",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)

    st.rerun()


# =====================================================
# LOGIN PROTECTION
# =====================================================

def require_login():

    if not st.session_state.get(
        "authenticated",
        False
    ):

        login_page()
        return False

    user = st.session_state.get("user")

    if not user:

        st.session_state.pop(
            "authenticated",
            None
        )

        login_page()
        return False

    return True
