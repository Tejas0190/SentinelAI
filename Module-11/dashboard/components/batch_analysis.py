
import os
import io
import hashlib
import secrets
import logging

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

from pathlib import Path
import joblib

from services.api_client import predict_batch, SentinelAPIError
from services.prediction_store import add_predictions

logger = logging.getLogger(__name__)


# --------------------------------------------------
# MODEL FEATURE CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    PROJECT_ROOT
    / "Module-7"
    / "models"
    / "final_threat_detection_model.pkl"
)



EXPECTED_MODEL_SHA256 = (
    "523d4f6aafe5242b55a38e4500951f3b35b1f5eae7d722dd7f5215d2c7b85724"
)


@st.cache_resource
def load_required_features():

    model_bytes = MODEL_PATH.read_bytes()

    actual_hash = hashlib.sha256(model_bytes).hexdigest()

    if not secrets.compare_digest(
        actual_hash,
        EXPECTED_MODEL_SHA256
    ):
        raise ValueError("Model integrity verification failed.")

    bundle = joblib.load(io.BytesIO(model_bytes))

    features = list(bundle["feature_columns"])

    if len(features) != 194:
        raise ValueError("Invalid model feature configuration.")

    if len(features) != len(set(features)):
        raise ValueError("Duplicate model features detected.")

    return features



# --------------------------------------------------
# BATCH RESULTS DISPLAY
# --------------------------------------------------

def display_batch_results(result):

    prediction_rows = result.get("results", [])

    if not prediction_rows:
        st.error("No prediction results were returned by the API.")
        return

    results_df = pd.DataFrame(prediction_rows)

    total_records = len(results_df)
    attack_count = int((results_df["prediction"] == 1).sum())
    normal_count = int((results_df["prediction"] == 0).sum())

    detection_rate = (
        (attack_count / total_records) * 100
        if total_records else 0
    )

    st.markdown("---")
    st.subheader("Batch Analysis Results")

    # KPI cards
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Records", total_records)
    col2.metric("Attacks Detected", attack_count)
    col3.metric("Normal Traffic", normal_count)
    col4.metric("Threat Detection Rate", f"{detection_rate:.2f}%")

    st.markdown("---")

    # Prediction distribution
    st.subheader("Threat Distribution")

    distribution_df = pd.DataFrame({
        "Classification": ["Attack", "Normal"],
        "Records": [attack_count, normal_count]
    })

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        fig = px.pie(
            distribution_df,
            names="Classification",
            values="Records",
            hole=0.55,
            title="Attack vs Normal Traffic"
        )

        fig.update_layout(
            height=350,
            legend_title="Classification"
        )

        st.plotly_chart(fig, use_container_width=True)

    with chart_col2:
        st.markdown("#### Classification Summary")

        st.write(f"**Attack records:** {attack_count}")
        st.write(f"**Normal records:** {normal_count}")
        st.write(f"**Detection rate:** {detection_rate:.2f}%")
        st.write(
            f"**Successful predictions:** "
            f"{result.get('successful_predictions', total_records)}"
        )

        st.write(
            f"**Decision threshold:** "
            f"{results_df['threshold'].iloc[0]:.2f}"
        )

    st.markdown("---")

    # Detailed prediction table
    st.subheader("Detailed Prediction Records")

    display_df = results_df.copy()

    display_df["attack_probability"] = (
        display_df["attack_probability"] * 100
    ).map(lambda value: f"{value:.2f}%")

    display_df["normal_probability"] = (
        display_df["normal_probability"] * 100
    ).map(lambda value: f"{value:.2f}%")

    display_df = display_df.rename(columns={
        "record_index": "Record Index",
        "prediction": "Prediction",
        "label": "Classification",
        "attack_probability": "Attack Probability",
        "normal_probability": "Normal Probability",
        "threshold": "Threshold",
        "status": "Status"
    })

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

    # Download original numeric results
    csv_data = results_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Batch Analysis Report",
        data=csv_data,
        file_name="sentinelai_batch_analysis_report.csv",
        mime="text/csv",
        type="primary"
    )


# --------------------------------------------------
# MAIN BATCH ANALYSIS PAGE
# --------------------------------------------------

def render_batch_analysis():

    st.header("Batch Analysis")

    st.caption(
        "Upload network traffic datasets to perform "
        "AI-powered batch threat detection."
    )

    # Retrieve API credentials from the environment.
    api_key = os.getenv("SENTINELAI_API_KEY")

    if not api_key:
        st.error(
            "Detection service authentication is not configured. "
            "Contact the administrator."
        )
        return

    # Load verified model features.
    try:
        required_features = load_required_features()

    except Exception:
        logger.exception("Model feature loading failed.")

        st.error(
            "Model feature configuration is unavailable. "
            "Contact the administrator."
        )
        return

    st.write(
        "Upload a CSV file containing network traffic records "
        "to detect potential threats using the SentinelAI model."
    )

    st.info(
        "The uploaded CSV must contain all 194 features "
        "required by the trained detection model."
    )

    uploaded_file = st.file_uploader(
        "Upload Network Traffic CSV",
        type=["csv"],
        key="batch_csv_upload"
    )

    if uploaded_file is None:
        return

    # Validate uploaded file size.
    if uploaded_file.size > 2 * 1024 * 1024:
        st.error("The uploaded CSV exceeds the 2 MB limit.")
        return

    try:

        file_bytes = uploaded_file.getvalue()

        # Identify the actual file content, not just its filename.
        file_hash = hashlib.sha256(file_bytes).hexdigest()

        # Read at most 101 records to enforce the batch limit.
        dataframe = pd.read_csv(
            io.BytesIO(file_bytes),
            nrows=101
        )

        if len(dataframe) == 0:
            st.error("The uploaded CSV contains no records.")
            return

        if len(dataframe) > 100:
            st.error(
                "Maximum 100 records allowed per batch. "
                "Please upload a smaller dataset."
            )
            return

        st.subheader("Dataset Preview")

        col1, col2 = st.columns(2)

        col1.metric("Total Records", len(dataframe))
        col2.metric("Total Columns", len(dataframe.columns))

        st.dataframe(
            dataframe.head(5),
            use_container_width=True
        )

        # Validate required features.
        missing_features = [
            feature for feature in required_features
            if feature not in dataframe.columns
        ]

        extra_features = [
            column for column in dataframe.columns
            if column not in required_features
        ]

        if missing_features:

            st.error(
                f"Missing {len(missing_features)} required features."
            )

            st.write("Missing features:", missing_features)
            return

        if extra_features:

            st.warning(
                f"Ignoring {len(extra_features)} extra columns."
            )

        # Validate numeric feature values.
        numeric_data = dataframe[required_features].apply(
            pd.to_numeric,
            errors="coerce"
        )

        if numeric_data.isnull().any().any():

            st.error(
                "CSV contains missing or non-numeric feature values. "
                "Please correct the dataset."
            )
            return

        if not np.isfinite(
            numeric_data.to_numpy(dtype=float)
        ).all():

            st.error(
                "CSV contains infinite or invalid numeric values."
            )
            return

        st.success(
            "CSV validation successful. "
            "All 194 model features are present."
        )

        if st.button(
            "Analyze Batch Dataset",
            type="primary"
        ):

            # Remove previous results before starting a new analysis.
            st.session_state.pop("batch_analysis_result", None)
            st.session_state.pop("batch_result_file_hash", None)

            try:

                records = numeric_data[
                    required_features
                ].to_dict(orient="records")

                with st.spinner(
                    "Analyzing network traffic..."
                ):

                    result = predict_batch(
                        records,
                        api_key
                    )

                prediction_rows = result.get("results", [])

                if len(prediction_rows) != len(dataframe):

                    st.error(
                        "The API returned an unexpected number "
                        "of prediction results."
                    )
                    return

                # Store predictions in shared dashboard history.
                add_predictions(
                    prediction_rows,
                    source_file=uploaded_file.name
                )

                # Preserve results for Streamlit reruns.
                st.session_state["batch_analysis_result"] = result

                st.session_state["batch_result_file_hash"] = (
                    file_hash
                )

                st.success(
                    "Batch analysis completed successfully!"
                )

            except SentinelAPIError as error:

                st.error(str(error))

            except Exception:

                logger.exception(
                    "Unexpected batch prediction failure."
                )

                st.error(
                    "Batch analysis could not be completed. "
                    "Please try again or contact the administrator."
                )

        # Display results only for matching file content.
        if (
            st.session_state.get("batch_result_file_hash")
            == file_hash
            and "batch_analysis_result" in st.session_state
        ):

            display_batch_results(
                st.session_state["batch_analysis_result"]
            )

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError
    ):

        st.error(
            "Invalid CSV file. Please upload a valid CSV document."
        )

    except Exception:

        logger.exception(
            "Unexpected batch analysis error."
        )

        st.error(
            "Unable to process the uploaded dataset. "
            "Please check the file or contact the administrator."
        )
