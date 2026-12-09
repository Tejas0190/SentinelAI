
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from services.prediction_store import get_prediction_history
from services.api_client import check_api_health


def render_overview():

    # Retrieve actual prediction history
    history = get_prediction_history()

    total = len(history)

    attacks = sum(
        1 for record in history
        if record.get("prediction") == 1
    )

    normal = sum(
        1 for record in history
        if record.get("prediction") == 0
    )

    detection_rate = (
        (attacks / total) * 100 if total else 0
    )

    # Check API status
    health = check_api_health()
    api_healthy = health.get("status") == "healthy"

    # Header
    st.markdown("""
    <div style="display:flex;justify-content:space-between;
                align-items:center;margin-bottom:25px;">
        <div>
            <div style="color:#19C0BA;font-size:12px;
                        letter-spacing:2px;font-weight:700;">
                SECURITY INTELLIGENCE
            </div>
            <h1 style="margin:5px 0;">Overview</h1>
            <p style="color:#91A5A9;margin:0;">
                Monitor your AI-powered threat detection environment.
            </p>
        </div>
        <div style="background:#10252B;border:1px solid #19414A;
                    padding:10px 16px;border-radius:8px;">
            <span style="color:#19C0BA;">●</span>
            <span style="color:#D5E1E2;"> SentinelAI Dashboard</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # KPI Cards
    st.markdown("### Security Metrics")

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        (col1, "TOTAL ANALYZED", total, "Records processed"),
        (col2, "THREATS DETECTED", attacks, "Attack classifications"),
        (col3, "NORMAL TRAFFIC", normal, "Normal classifications"),
        (col4, "DETECTION RATE", f"{detection_rate:.2f}%",
         "Percentage classified as attacks")
    ]

    for column, label, value, description in metrics:
        with column:
            st.markdown(f"""
            <div style="background:linear-gradient(145deg,#10252B,#091619);
                        border:1px solid #19414A;border-radius:12px;
                        padding:20px;min-height:125px;">
                <div style="color:#91A5A9;font-size:11px;
                            letter-spacing:1px;font-weight:600;">
                    {label}
                </div>
                <div style="font-size:27px;font-weight:800;
                            color:#19C0BA;margin-top:12px;">
                    {value}
                </div>
                <div style="font-size:11px;color:#91A5A9;margin-top:5px;">
                    {description}
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Analytics panels
    left, right = st.columns([1.6, 1])

    with left:

        st.markdown("### Threat Activity")

        if history:

            activity = pd.DataFrame({
                "Analysis": range(1, total + 1),
                "Attack Probability": [
                    record.get("attack_probability", 0) * 100
                    for record in history
                ]
            })

            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=activity["Analysis"],
                y=activity["Attack Probability"],
                mode="lines+markers",
                name="Attack Probability",
                line=dict(color="#19C0BA", width=3),
                marker=dict(size=8)
            ))

            fig.add_hline(
                y=40,
                line_dash="dash",
                line_color="#D94B4B",
                annotation_text="40% Decision Threshold"
            )

            fig.update_layout(
                height=320,
                paper_bgcolor="#091619",
                plot_bgcolor="#091619",
                font=dict(color="#D5E1E2"),
                xaxis_title="Analysis Sequence",
                yaxis_title="Attack Probability (%)",
                yaxis=dict(range=[0, 100]),
                margin=dict(l=20, r=20, t=30, b=40),
                legend=dict(orientation="h")
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No prediction activity available yet.")

    with right:

        st.markdown("### Threat Distribution")

        if total > 0:

            fig = go.Figure(data=[go.Pie(
                labels=["Attacks", "Normal"],
                values=[attacks, normal],
                hole=0.65,
                marker=dict(
                    colors=["#D94B4B", "#19C0BA"]
                ),
                textinfo="label+percent"
            )])

            fig.update_layout(
                height=320,
                paper_bgcolor="#091619",
                plot_bgcolor="#091619",
                font=dict(color="#D5E1E2"),
                showlegend=False,
                margin=dict(l=10, r=10, t=30, b=10)
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No distribution data available yet.")

    # Recent activity
    st.markdown("### Recent Detection Activity")

    if history:

        recent_records = []

        for index, record in enumerate(reversed(history[-10:]), 1):

            is_attack = record.get("prediction") == 1

            recent_records.append({
                "Record": index,
                "Classification": record.get("label", "Unknown"),
                "Attack Probability": (
                    f"{record.get('attack_probability', 0) * 100:.2f}%"
                ),
                "Status": record.get("status", "Unknown")
            })

        st.dataframe(
            pd.DataFrame(recent_records),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No detection records yet. Run a single or batch analysis "
            "to populate this section."
        )

    # API status
    st.markdown("### Backend Service Status")

    if api_healthy:

        col1, col2, col3 = st.columns(3)

        col1.metric("API Status", "HEALTHY")
        col2.metric(
            "Model Status",
            "LOADED" if health.get("model_loaded") else "NOT LOADED"
        )
        col3.metric(
            "Model Features",
            health.get("feature_count", 0)
        )

    else:
        st.error("SentinelAI API is unavailable.")
