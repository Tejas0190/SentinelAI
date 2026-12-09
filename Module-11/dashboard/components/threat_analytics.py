
import streamlit as st
import pandas as pd
import plotly.express as px

from services.prediction_store import get_prediction_history


def render_threat_analytics():

    st.title("Threat Intelligence & Analytics")
    st.caption(
        "Analyze historical predictions, attack patterns, "
        "risk levels, and source-file activity."
    )

    # ------------------------------------------
    # LOAD HISTORICAL DATA
    # ------------------------------------------

    records = get_prediction_history()

    if not records:
        st.info("No prediction records available for analysis.")
        return

    df = pd.DataFrame(records)

    required_columns = [
        "prediction",
        "label",
        "attack_probability",
        "normal_probability",
        "source_file",
        "created_at"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        st.error(
            f"Database is missing required columns: {missing_columns}"
        )
        return

    df["created_at"] = pd.to_datetime(
        df["created_at"],
        errors="coerce",
        utc=True
    )

    df["attack_probability"] = pd.to_numeric(
        df["attack_probability"],
        errors="coerce"
    )

    df["normal_probability"] = pd.to_numeric(
        df["normal_probability"],
        errors="coerce"
    )

    df["prediction"] = pd.to_numeric(
        df["prediction"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "created_at",
            "attack_probability",
            "normal_probability",
            "prediction"
        ]
    )

    if df.empty:
        st.warning("No valid prediction records are available.")
        return

    # Convert probabilities to percentages.
    df["attack_probability_pct"] = (
        df["attack_probability"] * 100
    )

    df["normal_probability_pct"] = (
        df["normal_probability"] * 100
    )

    # Convert timestamps to Indian Standard Time.
    df["created_at"] = df["created_at"].dt.tz_convert(
        "Asia/Kolkata"
    )

    df["date"] = df["created_at"].dt.date

    # ------------------------------------------
    # TIME PERIOD FILTER
    # ------------------------------------------

    st.subheader("Analytics Filters")

    min_date = df["date"].min()
    max_date = df["date"].max()

    selected_dates = st.date_input(
        "Select analysis date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, tuple):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates
        else:
            start_date = selected_dates[0]
            end_date = selected_dates[0]
    else:
        start_date = selected_dates
        end_date = selected_dates

    filtered_df = df[
        (df["date"] >= start_date)
        & (df["date"] <= end_date)
    ].copy()

    if filtered_df.empty:
        st.warning("No prediction records found in this date range.")
        return

    # ------------------------------------------
    # KEY SECURITY METRICS
    # ------------------------------------------

    total_records = len(filtered_df)

    attack_records = filtered_df[
        filtered_df["prediction"] == 1
    ]

    normal_records = filtered_df[
        filtered_df["prediction"] == 0
    ]

    total_attacks = len(attack_records)
    total_normal = len(normal_records)

    attack_rate = (
        total_attacks / total_records
    ) * 100

    average_attack_probability = (
        filtered_df["attack_probability_pct"].mean()
    )

    high_risk_records = filtered_df[
        filtered_df["attack_probability"] >= 0.80
    ]

    st.divider()
    st.subheader("Security Intelligence Overview")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Predictions",
        total_records
    )

    col2.metric(
        "Attack Predictions",
        total_attacks
    )

    col3.metric(
        "Normal Predictions",
        total_normal
    )

    col4.metric(
        "Attack Prediction Rate",
        f"{attack_rate:.1f}%"
    )

    col5.metric(
        "High-Risk Records",
        len(high_risk_records)
    )

    st.metric(
        "Average Attack Probability",
        f"{average_attack_probability:.2f}%"
    )

    # ------------------------------------------
    # THREAT DISTRIBUTION
    # ------------------------------------------

    st.divider()
    st.subheader("Threat Distribution")

    distribution_df = pd.DataFrame({
        "Classification": ["Attack", "Normal"],
        "Records": [total_attacks, total_normal]
    })

    fig_distribution = px.pie(
        distribution_df,
        names="Classification",
        values="Records",
        hole=0.55,
        title="Attack vs Normal Predictions"
    )

    st.plotly_chart(
        fig_distribution,
        use_container_width=True
    )

    # ------------------------------------------
    # THREAT TRENDS
    # ------------------------------------------

    st.divider()
    st.subheader("Threat Trends Over Time")

    trend_df = (
        filtered_df
        .groupby(["date", "label"])
        .size()
        .reset_index(name="record_count")
    )

    fig_trend = px.line(
        trend_df,
        x="date",
        y="record_count",
        color="label",
        markers=True,
        title="Daily Attack and Normal Predictions"
    )

    fig_trend.update_layout(
        xaxis_title="Date",
        yaxis_title="Number of Predictions",
        legend_title="Classification"
    )

    st.plotly_chart(
        fig_trend,
        use_container_width=True
    )

    # ------------------------------------------
    # SOURCE FILE ANALYSIS
    # ------------------------------------------

    st.divider()
    st.subheader("Source File Analysis")

    source_df = (
        filtered_df
        .groupby("source_file")
        .agg(
            total_records=("prediction", "count"),
            attack_predictions=("prediction", "sum"),
            average_attack_probability=(
                "attack_probability_pct",
                "mean"
            )
        )
        .reset_index()
    )

    source_df["normal_predictions"] = (
        source_df["total_records"]
        - source_df["attack_predictions"]
    )

    fig_source = px.bar(
        source_df,
        x="source_file",
        y=["attack_predictions", "normal_predictions"],
        barmode="group",
        title="Predictions by Source File"
    )

    fig_source.update_layout(
        xaxis_title="Source File",
        yaxis_title="Number of Predictions",
        legend_title="Classification"
    )

    st.plotly_chart(
        fig_source,
        use_container_width=True
    )

    st.dataframe(
        source_df.round(2),
        use_container_width=True,
        hide_index=True
    )

    # ------------------------------------------
    # RISK ANALYSIS
    # ------------------------------------------

    st.divider()
    st.subheader("Risk Analysis")

    fig_risk = px.histogram(
        filtered_df,
        x="attack_probability_pct",
        nbins=10,
        title="Distribution of Attack Probabilities"
    )

    fig_risk.update_layout(
        xaxis_title="Attack Probability (%)",
        yaxis_title="Number of Records"
    )

    st.plotly_chart(
        fig_risk,
        use_container_width=True
    )

    risk_columns = [
        "id",
        "label",
        "attack_probability_pct",
        "source_file",
        "created_at"
    ]

    available_risk_columns = [
        column for column in risk_columns
        if column in high_risk_records.columns
    ]

    st.write("High-Risk Records (Attack probability ≥ 80%)")

    if high_risk_records.empty:
        st.info("No records meet the high-risk threshold.")
    else:
        st.dataframe(
            high_risk_records[available_risk_columns],
            use_container_width=True,
            hide_index=True
        )

    # ------------------------------------------
    # EXPORT ANALYTICS
    # ------------------------------------------

    st.divider()
    st.subheader("Export Analytics")

    export_df = filtered_df.copy()

    export_df["created_at"] = (
        export_df["created_at"].astype(str)
    )

    csv_data = export_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Analytics Report",
        data=csv_data,
        file_name="sentinelai_threat_analytics.csv",
        mime="text/csv"
    )
