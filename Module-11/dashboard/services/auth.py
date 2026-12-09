
import os
import hashlib
import secrets
import time
import streamlit as st


# --------------------------------------------------
# AUTHENTICATION CONFIGURATION
# --------------------------------------------------

PBKDF2_ITERATIONS = 600_000
SESSION_TIMEOUT = 1800  # 30 minutes
MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 60


# --------------------------------------------------
# VERIFY CREDENTIALS
# --------------------------------------------------

def verify_credentials(username, password):

    expected_username = os.getenv(
        "SENTINELAI_DASHBOARD_USERNAME"
    )

    password_hash = os.getenv(
        "SENTINELAI_DASHBOARD_PASSWORD_HASH"
    )

    if not expected_username or not password_hash:
        return False

    try:
        salt_hex, hash_hex = password_hash.split(":", 1)

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        if len(salt) < 16 or len(expected_hash) != 32:
            return False

        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            PBKDF2_ITERATIONS
        )

        username_valid = secrets.compare_digest(
            username.encode("utf-8"),
            expected_username.encode("utf-8")
        )

        password_valid = secrets.compare_digest(
            calculated_hash,
            expected_hash
        )

        return username_valid and password_valid

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# SESSION MANAGEMENT
# --------------------------------------------------

def initialize_auth_session():

    defaults = {
        "authenticated": False,
        "authenticated_user": None,
        "last_activity": 0,
        "login_attempts": 0,
        "lockout_until": 0
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def logout():

    st.session_state.clear()
    st.rerun()


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

def render_login():

    st.title("🛡️ SentinelAI")
    st.caption("Security Operations Center | Secure Access")

    if not (
        os.getenv("SENTINELAI_DASHBOARD_USERNAME")
        and os.getenv("SENTINELAI_DASHBOARD_PASSWORD_HASH")
    ):
        st.error("Dashboard authentication is not configured.")
        st.stop()

    current_time = time.monotonic()

    if current_time < st.session_state.lockout_until:

        remaining = int(
            st.session_state.lockout_until - current_time
        ) + 1

        st.error(
            f"Too many failed login attempts. "
            f"Try again in {remaining} seconds."
        )

        if st.button("Check lockout status"):
            st.rerun()

        st.stop()

    with st.form("sentinelai_login", clear_on_submit=True):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Sign In",
            use_container_width=True
        )

    if submitted:

        if verify_credentials(username, password):

            st.session_state.authenticated = True
            st.session_state.authenticated_user = username
            st.session_state.last_activity = time.monotonic()
            st.session_state.login_attempts = 0
            st.session_state.lockout_until = 0

            st.rerun()

        else:

            st.session_state.login_attempts += 1

            if (
                st.session_state.login_attempts
                >= MAX_LOGIN_ATTEMPTS
            ):

                st.session_state.lockout_until = (
                    time.monotonic()
                    + LOGIN_LOCKOUT_SECONDS
                )

                st.session_state.login_attempts = 0

                st.rerun()

            st.error("Invalid username or password.")


# --------------------------------------------------
# AUTHENTICATION GUARD
# --------------------------------------------------

def require_authentication():

    initialize_auth_session()

    if st.session_state.authenticated:

        current_time = time.monotonic()

        if (
            current_time - st.session_state.last_activity
            >= SESSION_TIMEOUT
        ):
            logout()

        st.session_state.last_activity = current_time

        return True

    render_login()

    st.stop()
