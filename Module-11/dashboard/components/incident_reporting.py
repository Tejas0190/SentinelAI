
import os
import json
import logging

import streamlit as st

from services.api_client import (
    check_reporting_health,
    get_reporting_alerts,
    generate_ai_incident_report,
    SentinelAPIError
)


logger = logging.getLogger(__name__)


# --------------------------------------------------
# REPORTING CONFIGURATION
# --------------------------------------------------

REPORT_SESSION_KEY = "ai_incident_report"

SEVERITY_LEVELS = [
    "All",
    "Critical",
    "High",
    "Medium",
    "Low"
]

ALERT_STATUSES = [
    "All",
    "New",
    "Acknowledged",
    "Resolved"
]


# --------------------------------------------------
# HUMAN-READABLE REPORT EXPORT
# --------------------------------------------------

def build_text_report(report):

    evidence = report["authoritative_evidence"]

    incident = evidence["incident"]

    detection = evidence["detection"]

    analysis = report["ai_analysis"]

    metrics = report["performance_metrics"]

    lines = [

        "=" * 70,

        "SENTINELAI - AI SECURITY INCIDENT REPORT",

        "=" * 70,

        "",

        f"Report version: {report['report_version']}",

        f"Generated at: {report['generated_at']}",

        f"Report status: {report['report_status']}",

        f"Validation: {report['validation_status']}",

        "Analyst review required: Yes",

        "",

        "AUTHORITATIVE INCIDENT EVIDENCE",

        "-" * 70,

        f"Alert ID: {incident['alert_id']}",

        f"Prediction ID: {incident['prediction_id']}",

        f"Severity: {incident['severity']}",

        f"Alert status at generation: {incident['status']}",

        f"Detection model: {detection['model']}",

        f"Classification: {detection['classification']}",

        (
            "Attack probability: "
            f"{detection['attack_probability_percent']:.2f}%"
        ),

        (
            "Normal probability: "
            f"{detection['normal_probability_percent']:.2f}%"
        ),

        (
            "Decision threshold: "
            f"{detection['decision_threshold']:.2f}"
        ),

        "",

        "AI-GENERATED ANALYSIS - UNVERIFIED DRAFT",

        "-" * 70
    ]

    text_sections = [

        ("INCIDENT TITLE", "incident_title"),

        ("EXECUTIVE SUMMARY", "executive_summary"),

        ("INCIDENT DESCRIPTION", "incident_description"),

        ("POTENTIAL IMPACT", "potential_impact")
    ]

    for title, field in text_sections:

        lines.extend([

            "",

            title,

            "-" * 70,

            analysis[field]
        ])

    list_sections = [

        ("INVESTIGATION STEPS", "investigation_steps"),

        (
            "REMEDIATION RECOMMENDATIONS",
            "remediation_recommendations"
        ),

        ("EVIDENCE LIMITATIONS", "evidence_limitations")
    ]

    for title, field in list_sections:

        lines.extend(["", title, "-" * 70])

        for index, item in enumerate(
            analysis[field],
            start=1
        ):

            lines.append(f"{index}. {item}")

    lines.extend([

        "",

        "UNAVAILABLE SOURCE EVIDENCE",

        "-" * 70
    ])

    for item in evidence["unknown_information"]:

        lines.append(f"- {item}")

    lines.extend([

        "",

        "REVIEW WARNINGS",

        "-" * 70
    ])

    for warning in report["review_warnings"]:

        lines.append(f"- {warning}")

    lines.extend([

        "",

        "REMEDIATION POLICY",

        "-" * 70,

        report["remediation_policy"],

        "",

        "AI GENERATION METRICS",

        "-" * 70,

        f"AI model: {metrics.get('model', 'Unknown')}",

        (
            "Generation duration: "
            f"{metrics.get('total_duration_seconds', 0)} seconds"
        ),

        (
            "Generated tokens: "
            f"{metrics.get('generated_tokens', 0)}"
        ),

        (
            "Generation speed: "
            f"{metrics.get('tokens_per_second', 0)} tokens/sec"
        ),

        "",

        "=" * 70,

        "END OF REPORT",

        "Independent analyst review is mandatory.",

        "=" * 70
    ])

    return "\n".join(lines)


# --------------------------------------------------
# DISPLAY AI-GENERATED LIST SECTIONS
# --------------------------------------------------

def display_report_list(title, items):

    st.subheader(title)

    for index, item in enumerate(items, start=1):

        # Display generated content as plain text.
        st.text(f"{index}. {item}")


# --------------------------------------------------
# DISPLAY GENERATED INCIDENT REPORT
# --------------------------------------------------

def display_incident_report(report):

    evidence = report["authoritative_evidence"]

    incident = evidence["incident"]

    detection = evidence["detection"]

    analysis = report["ai_analysis"]

    metrics = report["performance_metrics"]

    st.divider()

    st.header("Generated Incident Report")

    st.warning(
        "DRAFT REPORT — Independent analyst review required."
    )

    st.success(
        "Report structure and numerical content "
        "policy validation passed."
    )

    st.caption(
        f"Generated at: {report['generated_at']}"
    )

    # ----------------------------------------------
    # AUTHORITATIVE INCIDENT EVIDENCE
    # ----------------------------------------------

    st.subheader("Authoritative Detection Evidence")

    st.caption(
        "These values originate from SentinelAI's "
        "database, not the generative AI model."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Alert ID",
        incident["alert_id"]
    )

    col2.metric(
        "Prediction ID",
        incident["prediction_id"]
    )

    col3.metric(
        "Severity",
        incident["severity"]
    )

    col4.metric(
        "Alert Status at Generation",
        incident["status"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Classification",
        detection["classification"]
    )

    col2.metric(
        "Attack Probability",
        f"{detection['attack_probability_percent']:.2f}%"
    )

    col3.metric(
        "Normal Probability",
        f"{detection['normal_probability_percent']:.2f}%"
    )

    col4.metric(
        "Decision Threshold",
        f"{detection['decision_threshold']:.2f}"
    )

    st.text(
        f"Detection model: {detection['model']}"
    )

    st.info(
        "An attack prediction does not establish "
        "a confirmed security breach."
    )

    st.divider()

    # ----------------------------------------------
    # AI-GENERATED REPORT NARRATIVE
    # ----------------------------------------------

    st.header("AI-Generated Incident Analysis")

    st.caption(
        "The following content is generated by the local "
        "LLM and requires independent factual verification."
    )

    st.subheader("Incident Title")

    st.text(analysis["incident_title"])

    st.subheader("Executive Summary")

    st.text(analysis["executive_summary"])

    st.subheader("Incident Description")

    st.text(analysis["incident_description"])

    st.subheader("Potential Impact")

    st.text(analysis["potential_impact"])

    st.divider()

    # ----------------------------------------------
    # INVESTIGATION AND REMEDIATION
    # ----------------------------------------------

    display_report_list(
        "Recommended Investigation Steps",
        analysis["investigation_steps"]
    )

    display_report_list(
        "Remediation Recommendations",
        analysis["remediation_recommendations"]
    )

    st.warning(
        "All disruptive remediation actions require "
        "independent analyst validation and explicit "
        "authorization before execution."
    )

    st.divider()

    # ----------------------------------------------
    # EVIDENCE LIMITATIONS
    # ----------------------------------------------

    display_report_list(
        "AI-Identified Evidence Limitations",
        analysis["evidence_limitations"]
    )

    with st.expander("Unavailable Source Evidence"):

        for item in evidence["unknown_information"]:

            st.text(f"- {item}")

    # ----------------------------------------------
    # REPORT VALIDATION AND SAFETY WARNINGS
    # ----------------------------------------------

    st.subheader("Report Validation and Safety Review")

    st.text(
        f"Validation: {report['validation_status']}"
    )

    for warning in report["review_warnings"]:

        st.warning(warning)

    st.info(report["remediation_policy"])

    st.divider()

    # ----------------------------------------------
    # AI PERFORMANCE METRICS
    # ----------------------------------------------

    st.subheader("AI Generation Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "AI Model",
        metrics.get("model", "Unknown")
    )

    col2.metric(
        "Generation Time",
        f"{metrics.get('total_duration_seconds', 0):.2f}s"
    )

    col3.metric(
        "Generated Tokens",
        metrics.get("generated_tokens", 0)
    )

    col4.metric(
        "Tokens / Second",
        f"{metrics.get('tokens_per_second', 0):.2f}"
    )

    with st.expander("Technical Generation Details"):

        st.json(metrics)

    # ----------------------------------------------
    # REPORT EXPORT
    # ----------------------------------------------

    st.divider()

    st.subheader("Export Incident Report")

    st.caption(
        "Exported reports retain their draft status, "
        "evidence limitations and analyst review warnings."
    )

    alert_id = incident["alert_id"]

    json_report = json.dumps(

        report,

        indent=4,

        ensure_ascii=False,

        allow_nan=False

    ).encode("utf-8")

    text_report = build_text_report(
        report
    ).encode("utf-8")

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(

            label="Download JSON Report",

            data=json_report,

            file_name=(
                f"sentinelai_incident_{alert_id}.json"
            ),

            mime="application/json",

            use_container_width=True
        )

    with col2:

        st.download_button(

            label="Download Incident Report",

            data=text_report,

            file_name=(
                f"sentinelai_incident_{alert_id}.txt"
            ),

            mime="text/plain",

            use_container_width=True,

            type="primary"
        )

    with st.expander("View Complete Structured Report"):

        st.json(report)


# --------------------------------------------------
# MAIN AI INCIDENT REPORTING PAGE
# --------------------------------------------------

def render_incident_reporting():

    st.header("AI Incident Reporting")

    st.caption(
        "Generate evidence-based security incident reports "
        "using SentinelAI's local generative AI engine."
    )

    api_key = os.getenv("SENTINELAI_API_KEY")

    if not api_key:

        st.error(
            "Detection service authentication is not configured. "
            "Contact the administrator."
        )

        return

    # ----------------------------------------------
    # CHECK REPORTING SERVICE HEALTH
    # ----------------------------------------------

    health = check_reporting_health(api_key)

    if health["status"] != "available":

        st.error(
            "The local AI reporting service is unavailable."
        )

        st.info(
            "Ensure that the FastAPI backend and "
            "Ollama service are running."
        )

        return

    st.success("Local AI reporting service is online.")

    # ----------------------------------------------
    # RETRIEVE SECURITY ALERTS
    # ----------------------------------------------

    try:

        alert_response = get_reporting_alerts(
            api_key
        )

        alerts = alert_response["alerts"]

    except SentinelAPIError as error:

        st.error(str(error))

        return

    except Exception:

        logger.exception(
            "Unable to retrieve reporting alerts."
        )

        st.error(
            "Unable to load security alerts."
        )

        return

    # ----------------------------------------------
    # REPORTING OVERVIEW
    # ----------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Available Alerts",
        len(alerts)
    )

    col2.metric(
        "AI Engine",
        health.get("configured_model", "Unknown")
    )

    col3.metric(
        "Processing",
        "Local"
    )

    col4.metric(
        "Review Mode",
        "Mandatory"
    )

    st.divider()

    if not alerts:

        st.info(
            "No security alerts are available. "
            "Perform threat analysis to generate alerts first."
        )

        return

    # ----------------------------------------------
    # ALERT FILTERING
    # ----------------------------------------------

    st.subheader("Select Security Incident")

    col1, col2 = st.columns(2)

    with col1:

        severity_filter = st.selectbox(

            "Filter by Severity",

            SEVERITY_LEVELS,

            key="reporting_severity_filter"
        )

    with col2:

        status_filter = st.selectbox(

            "Filter by Alert Status",

            ALERT_STATUSES,

            key="reporting_status_filter"
        )

    filtered_alerts = [

        alert

        for alert in alerts

        if (

            severity_filter == "All"

            or alert["severity"] == severity_filter
        )

        and (

            status_filter == "All"

            or alert["status"] == status_filter
        )
    ]

    if not filtered_alerts:

        st.info(
            "No alerts match the selected filters."
        )

        return

    alert_lookup = {

        alert["alert_id"]: alert

        for alert in filtered_alerts
    }

    def format_alert(alert_id):

        alert = alert_lookup[alert_id]

        return (

            f"Alert #{alert_id} | "

            f"{alert['severity']} | "

            f"{alert['status']} | "

            f"{alert['attack_probability'] * 100:.2f}%"
        )

    selected_alert_id = st.selectbox(

        "Available Security Alerts",

        options=list(alert_lookup.keys()),

        format_func=format_alert,

        key="reporting_selected_alert"
    )

    selected_alert = alert_lookup[
        selected_alert_id
    ]

    # ----------------------------------------------
    # SELECTED INCIDENT PREVIEW
    # ----------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Alert ID",

        selected_alert_id
    )

    col2.metric(

        "Severity",

        selected_alert["severity"]
    )

    col3.metric(

        "Attack Probability",

        f"{selected_alert['attack_probability'] * 100:.2f}%"
    )

    col4.metric(

        "Alert Status",

        selected_alert["status"]
    )

    st.caption(

        "Alert created: "

        f"{selected_alert['created_at']}"
    )

    st.info(
        "The AI engine receives restricted incident evidence. "
        "Numerical detection values are retained separately."
    )

    # ----------------------------------------------
    # REPORT GENERATION
    # ----------------------------------------------

    if st.button(

        "Generate AI Incident Report",

        type="primary",

        use_container_width=True
    ):

        # Remove previous results before regeneration.

        st.session_state.pop(
            REPORT_SESSION_KEY,
            None
        )

        try:

            with st.spinner(

                "Generating and validating the incident "
                "report using the local AI model..."
            ):

                result = generate_ai_incident_report(

                    selected_alert_id,

                    api_key
                )

            if result.get("status") != "success":

                st.error(
                    "Incident report generation failed."
                )

                return

            report = result["report"]

            report_alert_id = report[
                "authoritative_evidence"
            ]["incident"]["alert_id"]

            if (

                result.get("alert_id") != selected_alert_id

                or report_alert_id != selected_alert_id
            ):

                st.error(
                    "The generated report does not match "
                    "the selected incident."
                )

                return

            if report.get(
                "analyst_review_required"
            ) is not True:

                st.error(
                    "Mandatory report review validation failed."
                )

                return

            st.session_state[
                REPORT_SESSION_KEY
            ] = report

            st.success(
                "AI incident report generated successfully."
            )

        except SentinelAPIError as error:

            st.error(str(error))

        except Exception:

            logger.exception(
                "Unexpected incident reporting failure."
            )

            st.error(
                "Unable to generate the incident report. "
                "Please try again."
            )

    # ----------------------------------------------
    # DISPLAY REPORT FOR THE SELECTED INCIDENT
    # ----------------------------------------------

    saved_report = st.session_state.get(
        REPORT_SESSION_KEY
    )

    if saved_report is not None:

        try:

            saved_incident = saved_report[
                "authoritative_evidence"
            ]["incident"]

            if saved_incident["alert_id"] == selected_alert_id:

                if (
                    saved_incident["status"]
                    != selected_alert["status"]
                ):

                    st.warning(
                        "The alert status has changed since "
                        "this report was generated. "
                        "Regenerate for updated evidence."
                    )

                display_incident_report(
                    saved_report
                )

        except Exception:

            logger.exception(
                "Unable to display generated report."
            )

            st.session_state.pop(
                REPORT_SESSION_KEY,
                None
            )

            st.error(
                "The generated report could not be displayed. "
                "Please regenerate it."
            )
