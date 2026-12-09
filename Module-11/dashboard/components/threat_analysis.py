
import os
import json
import logging
import streamlit as st

from services.api_client import predict_single, SentinelAPIError
from services.prediction_store import add_predictions


logger = logging.getLogger(__name__)


def render_threat_analysis():

    st.markdown("## AI Threat Analysis")

    st.caption(
        "Submit network traffic features to the SentinelAI "
        "machine learning model for threat classification."
    )

    # Retrieve the API key securely from the environment.
    api_key = os.getenv("SENTINELAI_API_KEY")

    if not api_key:
        st.error(
            "Detection service authentication is not configured. "
            "Contact the administrator."
        )
        return

    uploaded_file = st.file_uploader(
        "Upload a single-record JSON file",
        type=["json"]
    )

    if uploaded_file is not None:

        # Validate uploaded file size.
        if uploaded_file.size > 2 * 1024 * 1024:
            st.error("The uploaded file exceeds the 2 MB limit.")
            return

        try:

            features = json.load(uploaded_file)

            # Validate the root JSON structure.
            if not isinstance(features, dict):
                st.error("The JSON file must contain a JSON object.")
                return

            if "features" in features:
                features = features["features"]

            if not isinstance(features, dict):
                st.error(
                    "The JSON file must contain a feature dictionary."
                )
                return

            st.success(f"Loaded {len(features)} features.")

            with st.expander("View submitted features"):
                st.json(features)

            if st.button(
                "Analyze Network Traffic",
                type="primary"
            ):

                try:

                    with st.spinner(
                        "Analyzing network traffic..."
                    ):
                        result = predict_single(
                            features,
                            api_key
                        )

                    add_predictions([result])

                    st.markdown("### Prediction Result")

                    if result["prediction"] == 1:
                        st.error("THREAT DETECTED")
                    else:
                        st.success("NORMAL TRAFFIC")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Classification",
                        result["label"]
                    )

                    col2.metric(
                        "Attack Probability",
                        f"{result['attack_probability'] * 100:.2f}%"
                    )

                    col3.metric(
                        "Normal Probability",
                        f"{result['normal_probability'] * 100:.2f}%"
                    )

                    st.write(
                        "**Decision threshold:**",
                        result["threshold"]
                    )

                    st.write(
                        "**Status:**",
                        result["status"]
                    )

                except SentinelAPIError as error:

                    # Display sanitized API errors.
                    st.error(str(error))

                except Exception:

                    # Log unexpected errors on the server.
                    logger.exception(
                        "Unexpected threat analysis failure."
                    )

                    st.error(
                        "Threat analysis could not be completed. "
                        "Please try again or contact the administrator."
                    )

        except (json.JSONDecodeError, UnicodeDecodeError):

            st.error(
                "Invalid JSON file. "
                "Please upload a valid JSON document."
            )

    else:

        st.info(
            "Upload a JSON file containing all 194 required "
            "model features to begin analysis."
        )
