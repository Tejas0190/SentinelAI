
import streamlit as st
import pandas as pd

from services.prediction_store import (
    get_alert_history,
    update_alert_status
)


def render_alert_management():

    st.title("Alert Management")
    st.caption(
        "Security alert monitoring, investigation, "
        "and incident lifecycle management."
    )

    # ------------------------------------------
    # LOAD ALERTS
    # ------------------------------------------

    alerts = get_alert_history()

    if not alerts:
        st.info(
            "No security alerts available. "
            "Run a prediction that identifies an attack "
            "to generate an alert."
        )
        return

    df = pd.DataFrame(alerts)

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce"
    )

    # ------------------------------------------
    # ALERT METRICS
    # ------------------------------------------

    total_alerts = len(df)

    critical_count = (
        df["severity"] == "Critical"
    ).sum()

    high_count = (
        df["severity"] == "High"
    ).sum()

    medium_count = (
        df["severity"] == "Medium"
    ).sum()

    low_count = (
        df["severity"] == "Low"
    ).sum()

    new_count = (
        df["status"] == "New"
    ).sum()

    acknowledged_count = (
        df["status"] == "Acknowledged"
    ).sum()

    resolved_count = (
        df["status"] == "Resolved"
    ).sum()

    st.subheader("Alert Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Alerts", total_alerts)
    col2.metric("Critical", int(critical_count))
    col3.metric("High", int(high_count))
    col4.metric("New Alerts", int(new_count))

    col5, col6, col7 = st.columns(3)

    col5.metric("Medium", int(medium_count))
    col6.metric("Low", int(low_count))
    col7.metric("Resolved", int(resolved_count))

    st.divider()

    # ------------------------------------------
    # FILTERS
    # ------------------------------------------

    st.subheader("Search and Filters")

    col1, col2, col3 = st.columns(3)

    with col1:
        severity_filter = st.selectbox(
            "Severity",
            ["All", "Critical", "High", "Medium", "Low"]
        )

    with col2:
        status_filter = st.selectbox(
            "Alert Status",
            ["All", "New", "Acknowledged", "Resolved"]
        )

    with col3:
        source_options = ["All"] + sorted(
            df["source_file"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        source_filter = st.selectbox(
            "Source File",
            source_options
        )

    search_term = st.text_input(
        "Search Alerts",
        placeholder="Search alert title, description or ID"
    )

    filtered_df = df.copy()

    if severity_filter != "All":
        filtered_df = filtered_df[
            filtered_df["severity"] == severity_filter
        ]

    if status_filter != "All":
        filtered_df = filtered_df[
            filtered_df["status"] == status_filter
        ]

    if source_filter != "All":
        filtered_df = filtered_df[
            filtered_df["source_file"] == source_filter
        ]

    if search_term:
        search_mask = (
            filtered_df["title"].astype(str).str.contains(
                search_term,
                case=False,
                na=False
            )
            |
            filtered_df["description"].astype(str).str.contains(
                search_term,
                case=False,
                na=False
            )
            |
            filtered_df["id"].astype(str).str.contains(
                search_term,
                case=False,
                na=False
            )
        )

        filtered_df = filtered_df[search_mask]

    st.write(
        f"Showing {len(filtered_df)} of {total_alerts} alerts."
    )

    # ------------------------------------------
    # ALERT TABLE
    # ------------------------------------------

    st.divider()
    st.subheader("Security Alerts")

    if filtered_df.empty:
        st.info("No alerts match the selected filters.")

    else:

        display_columns = [
            "id",
            "severity",
            "title",
            "status",
            "source_file",
            "attack_probability",
            "created_at"
        ]

        display_df = filtered_df[
            display_columns
        ].copy()

        display_df["attack_probability"] = (
            display_df["attack_probability"] * 100
        ).map(lambda value: f"{value:.2f}%")

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------------
        # ALERT INVESTIGATION
        # --------------------------------------

        st.divider()
        st.subheader("Alert Investigation")

        alert_ids = filtered_df["id"].tolist()

        selected_alert_id = st.selectbox(
            "Select Alert ID",
            alert_ids
        )

        selected_alert = filtered_df[
            filtered_df["id"] == selected_alert_id
        ].iloc[0]

        st.markdown(
            f"### {selected_alert['title']}"
        )

        col1, col2, col3 = st.columns(3)

        col1.write(
            f"**Severity:** {selected_alert['severity']}"
        )

        col2.write(
            f"**Status:** {selected_alert['status']}"
        )

        col3.write(
            f"**Prediction ID:** {selected_alert['prediction_id']}"
        )

        st.write(
            f"**Description:** {selected_alert['description']}"
        )

        st.write(
            f"**Source File:** {selected_alert['source_file']}"
        )

        st.write(
            f"**Attack Probability:** "
            f"{selected_alert['attack_probability'] * 100:.2f}%"
        )

        st.write(
            f"**Created At:** {selected_alert['created_at']}"
        )

        st.write(
            f"**Acknowledged At:** "
            f"{selected_alert['acknowledged_at'] or 'Not acknowledged'}"
        )

        st.write(
            f"**Resolved At:** "
            f"{selected_alert['resolved_at'] or 'Not resolved'}"
        )


        # --------------------------------------
        # ALERT STATUS MANAGEMENT
        # --------------------------------------

        st.divider()
        st.subheader("Update Alert Status")

        current_status = selected_alert["status"]

        st.write(f"Current status: **{current_status}**")

        status_options = [
            "New",
            "Acknowledged",
            "Resolved"
        ]

        new_status = st.selectbox(
            "Select New Status",
            status_options,
            index=status_options.index(current_status),
            key=f"status_select_{selected_alert_id}"
        )

        if new_status != current_status:

            if st.button(
                "Save Status Update",
                type="primary",
                key=f"save_alert_{selected_alert_id}",
                use_container_width=True
            ):

                updated = update_alert_status(
                    int(selected_alert_id),
                    new_status
                )

                if updated:
                    st.success(
                        f"Alert #{selected_alert_id} "
                        f"updated to {new_status}."
                    )
                    st.rerun()

                else:
                    st.error(
                        "Unable to update alert status."
                    )

        else:
            st.caption(
                "Select a different status to enable the save button."
            )


        # --------------------------------------
        # CSV EXPORT
        # --------------------------------------

        st.divider()
        st.subheader("Export Alerts")

        export_df = filtered_df.copy()

        export_df["created_at"] = (
            export_df["created_at"].astype(str)
        )

        csv_data = export_df.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="Download Alert Report",
            data=csv_data,
            file_name="sentinelai_alert_report.csv",
            mime="text/csv"
        )
