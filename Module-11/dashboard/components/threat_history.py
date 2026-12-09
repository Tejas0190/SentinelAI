
import streamlit as st
import pandas as pd

from services.prediction_store import (
    get_prediction_history,
    clear_prediction_history
)


def render_threat_history():

    st.title("Threat History")
    st.caption("Historical threat detection records stored in the SentinelAI database.")

    # --------------------------------------------------
    # LOAD HISTORICAL RECORDS
    # --------------------------------------------------

    try:
        records = get_prediction_history()

    except Exception as error:
        st.error(f"Unable to retrieve threat history: {error}")
        return

    if not records:
        st.info("No prediction records found in the database.")
        return

    df = pd.DataFrame(records)

    # Convert timestamp column
    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce"
    )

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    total_records = len(df)
    attack_count = int((df["label"] == "Attack").sum())
    normal_count = int((df["label"] == "Normal").sum())

    detection_rate = (
        (attack_count / total_records) * 100
        if total_records > 0 else 0
    )

    st.subheader("Historical Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Records", total_records)
    col2.metric("Threat Predictions", attack_count)
    col3.metric("Normal Predictions", normal_count)
    col4.metric("Attack Prediction Rate", f"{detection_rate:.1f}%")

    st.divider()

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------

    st.subheader("Search and Filters")

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        search_text = st.text_input(
            "Search",
            placeholder="Search source file, label, or status..."
        )

        selected_labels = st.multiselect(
            "Classification",
            options=sorted(df["label"].dropna().unique().tolist()),
            default=sorted(df["label"].dropna().unique().tolist())
        )

    with filter_col2:
        available_sources = sorted(
            df["source_file"].fillna("Unknown").unique().tolist()
        )

        selected_sources = st.multiselect(
            "Source File",
            options=available_sources,
            default=available_sources
        )

        available_statuses = sorted(
            df["status"].dropna().unique().tolist()
        )

        selected_statuses = st.multiselect(
            "Prediction Status",
            options=available_statuses,
            default=available_statuses
        )

    # Date filtering
    valid_dates = df["created_at"].dropna()

    if not valid_dates.empty:

        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()

        selected_dates = st.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    else:
        selected_dates = ()

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

    filtered_df = df.copy()

    filtered_df = filtered_df[
        filtered_df["label"].isin(selected_labels)
    ]

    filtered_df = filtered_df[
        filtered_df["source_file"].fillna("Unknown").isin(selected_sources)
    ]

    filtered_df = filtered_df[
        filtered_df["status"].isin(selected_statuses)
    ]

    if search_text.strip():

        search_columns = [
            "label",
            "status",
            "source_file"
        ]

        search_mask = filtered_df[search_columns].fillna(
            ""
        ).astype(str).apply(
            lambda column: column.str.contains(
                search_text.strip(),
                case=False,
                regex=False
            )
        ).any(axis=1)

        filtered_df = filtered_df[search_mask]

    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

        start_date, end_date = selected_dates

        filtered_df = filtered_df[
            filtered_df["created_at"].dt.date.between(
                start_date,
                end_date
            )
        ]

    # --------------------------------------------------
    # FILTERED RESULTS
    # --------------------------------------------------

    st.divider()
    st.subheader("Prediction Records")

    st.caption(f"Showing {len(filtered_df)} of {total_records} records.")

    if filtered_df.empty:

        st.warning("No records match the selected filters.")

    else:

        display_columns = [
            "id",
            "record_index",
            "label",
            "prediction",
            "attack_probability",
            "normal_probability",
            "threshold",
            "status",
            "source_file",
            "created_at"
        ]

        display_df = filtered_df[display_columns].copy()

        display_df["attack_probability"] = (
            display_df["attack_probability"] * 100
        ).round(2).astype(str) + "%"

        display_df["normal_probability"] = (
            display_df["normal_probability"] * 100
        ).round(2).astype(str) + "%"

        display_df["threshold"] = (
            display_df["threshold"] * 100
        ).round(2).astype(str) + "%"

        display_df["created_at"] = (
            display_df["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # --------------------------------------------------
        # EXPORT FILTERED RECORDS
        # --------------------------------------------------

        csv_data = filtered_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download Filtered History CSV",
            data=csv_data,
            file_name="sentinelai_threat_history.csv",
            mime="text/csv"
        )

        # --------------------------------------------------
        # RECORD DETAILS
        # --------------------------------------------------

        st.divider()
        st.subheader("Prediction Details")

        selected_record_id = st.selectbox(
            "Select Record ID",
            options=filtered_df["id"].tolist()
        )

        selected_record = filtered_df[
            filtered_df["id"] == selected_record_id
        ].iloc[0]

        detail_col1, detail_col2 = st.columns(2)

        with detail_col1:
            st.write("**Record ID:**", selected_record["id"])
            st.write("**Classification:**", selected_record["label"])
            st.write("**Prediction:**", selected_record["prediction"])
            st.write("**Source File:**", selected_record["source_file"])

        with detail_col2:
            st.write(
                "**Attack Probability:**",
                f"{selected_record['attack_probability'] * 100:.2f}%"
            )
            st.write(
                "**Normal Probability:**",
                f"{selected_record['normal_probability'] * 100:.2f}%"
            )
            st.write(
                "**Threshold:**",
                f"{selected_record['threshold'] * 100:.2f}%"
            )
            st.write("**Status:**", selected_record["status"])

        st.write(
            "**Created At:**",
            str(selected_record["created_at"])
        )

    # --------------------------------------------------
    # CLEAR HISTORY
    # --------------------------------------------------

    st.divider()
    st.subheader("Database Management")

    st.warning(
        "Clearing history permanently deletes all stored prediction records."
    )

    confirm_clear = st.checkbox(
        "I understand and want to permanently clear all prediction history."
    )

    if st.button(
        "Clear All Threat History",
        type="secondary",
        disabled=not confirm_clear
    ):

        try:
            clear_prediction_history()
            st.success("Prediction history cleared successfully.")
            st.rerun()

        except Exception as error:
            st.error(f"Unable to clear prediction history: {error}")
