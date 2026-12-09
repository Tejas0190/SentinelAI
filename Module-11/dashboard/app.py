
import streamlit as st
from services.auth import require_authentication, logout
from services.api_client import check_api_health
from services.prediction_store import initialize_prediction_store

st.set_page_config(
    page_title="SentinelAI | Security Operations Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- DESIGN SYSTEM ----------------


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #020607;
    color: #FBFBFB;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background: #071114;
    border-right: 1px solid #163039;
}

[data-testid="stSidebar"] > div {
    padding-top: 2rem;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

h1, h2, h3 {
    color: #FBFBFB !important;
    font-weight: 700 !important;
}

p, label, span {
    color: #B7C5C7;
}

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #10252B, #091619);
    border: 1px solid #19414A;
    padding: 20px;
    border-radius: 12px;
}

div[data-testid="stMetricLabel"] {
    color: #A9B9BB;
}

div[data-testid="stMetricValue"] {
    color: #19C0BA;
    font-weight: 700;
}

.stButton > button {
    background: #19C0BA;
    color: #020607;
    border: none;
    border-radius: 8px;
    font-weight: 700;
}

.stButton > button:hover {
    background: #368075;
    color: white;
}

hr {
    border-color: #163039;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: #D5E1E2;
}

div[data-testid="stAlert"] {
    background: #10252B;
    border: 1px solid #19414A;
}

</style>
""", unsafe_allow_html=True)

# ---------------- AUTHENTICATION ----------------

require_authentication()

initialize_prediction_store()

# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown(
        "<h2 style='color:#19C0BA;'>◈ SENTINEL<span style='color:white;'>AI</span></h2>",
        unsafe_allow_html=True
    )
    st.caption("SECURITY OPERATIONS CENTER")
    st.divider()

    st.markdown("**ACCOUNT**")

    st.caption(
        f"Signed in as: {st.session_state.authenticated_user}"
    )

    if st.button("Logout", use_container_width=True):
        logout()
    st.divider()

    page = st.radio(
    "NAVIGATION",
    [
        "Overview",
        "Threat Analysis",
        "Batch Analysis",
        "Threat History",
        "Threat Intelligence & Analytics",
        "Alert Management",
        "AI Incident Reporting",
        "API Health"
    ],
    label_visibility="visible"
)

    st.divider()

    st.markdown("**SYSTEM**")
    st.caption("AI Threat Detection Platform")
    st.caption("Model: Random Forest")
    st.caption("Version: 1.0")

# ---------------- MAIN HEADER ----------------

st.markdown(
    """
    <div style="
        background:linear-gradient(100deg,#10252B,#071114);
        border:1px solid #19414A;
        border-radius:14px;
        padding:24px 28px;
        margin-bottom:25px;
    ">
        <div style="color:#19C0BA;font-size:12px;font-weight:700;
                    letter-spacing:2px;">
            SENTINELAI / SECURITY INTELLIGENCE
        </div>
        <h1 style="margin:8px 0 5px 0;">
            Security Operations Center
        </h1>
        <p style="margin:0;color:#A9B9BB;">
            AI-powered threat detection and security analytics platform
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

# ---------------- PAGE CONTENT ----------------


# ---------------- PAGE CONTENT ----------------

if page == "Overview":
    from components.overview import render_overview
    render_overview()

elif page == "Threat Analysis":
    from components.threat_analysis import render_threat_analysis
    render_threat_analysis()

elif page == "Batch Analysis":
    from components.batch_analysis import render_batch_analysis
    render_batch_analysis()
elif page == "Threat History":
    from components.threat_history import render_threat_history
    render_threat_history()
elif page == "Threat Intelligence & Analytics":
    from components.threat_analytics import render_threat_analytics
    render_threat_analytics()
elif page == "Alert Management":
    from components.alert_management import render_alert_management
    render_alert_management()
elif page == "AI Incident Reporting":

    from components.incident_reporting import (
        render_incident_reporting
    )

    render_incident_reporting()
elif page == "API Health":

    st.header("API Health Monitoring")
    st.caption("Live connection status of SentinelAI detection services.")

    health = check_api_health()

    if health.get("status") == "healthy":

        st.success("SentinelAI API is operational")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("API Status", "HEALTHY")

        with col2:
            st.metric(
                "Model Status",
                "LOADED" if health.get("model_loaded") else "NOT LOADED"
            )

        with col3:
            st.metric(
                "Model Features",
                health.get("feature_count", 0)
            )

        st.markdown("### Model Information")

        st.write("**Service:**", health.get("service", "Unknown"))
        st.write("**Algorithm:**", health.get("model_type", "Unknown"))

    else:
        st.error("SentinelAI API is unavailable")
        st.write(health.get("error", "Unable to connect to the backend."))


