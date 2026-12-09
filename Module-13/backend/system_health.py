
import time
import sqlite3

from datetime import datetime, timezone
from contextlib import closing

import requests

from fastapi import APIRouter, Depends


# ==================================================
# CONFIGURATION
# ==================================================

OLLAMA_URL = "http://127.0.0.1:11434"

EXPECTED_MODEL = "qwen3:4b"

EXPECTED_FEATURES = 194

STARTED_AT = time.monotonic()


def elapsed_ms(start):

    return round(
        (time.perf_counter() - start) * 1000,
        2,
    )


def service_result(
    name,
    status,
    detail,
    latency=None,
):

    return {
        "name": name,
        "status": status,
        "detail": detail,
        "response_time_ms": latency,
    }


# ==================================================
# DATABASE HEALTH
# ==================================================

def check_database(database_path):

    start = time.perf_counter()

    try:

        uri = (
            database_path.resolve().as_uri()
            + "?mode=ro"
        )

        with closing(
            sqlite3.connect(
                uri,
                uri=True,
                timeout=3,
            )
        ) as connection:

            connection.execute(
                "SELECT id FROM predictions LIMIT 1"
            ).fetchone()

            connection.execute(
                "SELECT id FROM alerts LIMIT 1"
            ).fetchone()

        return service_result(
            "Security Database",
            "available",
            "SQLite prediction and alert tables are readable.",
            elapsed_ms(start),
        )

    except sqlite3.Error:

        return service_result(
            "Security Database",
            "unavailable",
            "Database or required tables are unavailable.",
            elapsed_ms(start),
        )


# ==================================================
# OLLAMA AND MODEL HEALTH
# ==================================================

def check_ollama():

    start = time.perf_counter()

    try:

        with requests.Session() as client:

            client.trust_env = False

            response = client.get(
                f"{OLLAMA_URL}/api/tags",
                timeout=(2, 5),
                allow_redirects=False,
            )

            if response.status_code != 200:

                raise ValueError()

            payload = response.json()

            models = payload["models"]

            if not isinstance(models, list):

                raise ValueError()

            installed_models = {

                item.get("name") or item.get("model")

                for item in models

                if isinstance(item, dict)

            }

        installed = EXPECTED_MODEL in installed_models

        return [

            service_result(
                "Ollama Runtime",
                "available",
                "Local Ollama API is responding.",
                elapsed_ms(start),
            ),

            service_result(
                "Qwen Language Model",
                "available" if installed else "unavailable",
                (
                    f"{EXPECTED_MODEL} is installed. "
                    "Inference has not been tested by this probe."
                    if installed
                    else f"{EXPECTED_MODEL} is not installed."
                ),
            ),

        ]

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
    ):

        return [

            service_result(
                "Ollama Runtime",
                "unavailable",
                "Unable to retrieve the local model inventory.",
                elapsed_ms(start),
            ),

            service_result(
                "Qwen Language Model",
                "unknown",
                "Model availability could not be verified.",
            ),

        ]


# ==================================================
# SYSTEM HEALTH ROUTER
# ==================================================

def create_system_health_router(
    require_session,
    get_internal_api,
    database_path,
):

    router = APIRouter(

        prefix="/api/system",

        dependencies=[
            Depends(require_session)
        ],

    )

    @router.get("/health")
    def system_health():

        services = [

            service_result(
                "Backend Gateway",
                "available",
                "Authenticated SentinelAI gateway is responding.",
            )

        ]

        # Detection API

        start = time.perf_counter()

        detection = get_internal_api("/health")

        detection_available = (

            detection is not None

            and detection.get("status") == "healthy"

        )

        services.append(

            service_result(
                "Detection API",
                "available"
                if detection_available
                else "unavailable",
                (
                    "Module 10 prediction API is healthy."
                    if detection_available
                    else "Detection API health check failed."
                ),
                elapsed_ms(start),
            )

        )

        # Random Forest model

        model_available = (

            detection_available

            and detection.get("model_loaded") is True

            and detection.get("model_type")
                == "RandomForestClassifier"

            and detection.get("feature_count")
                == EXPECTED_FEATURES

        )

        services.append(

            service_result(
                "Random Forest Model",
                (
                    "unknown"
                    if not detection_available
                    else "available"
                    if model_available
                    else "unavailable"
                ),
                (
                    "Random Forest loaded with 194 features."
                    if model_available
                    else "Expected model configuration could not be verified."
                ),
            )

        )

        # SQLite database

        services.append(
            check_database(database_path)
        )

        # Ollama and installed model

        services.extend(check_ollama())

        # Reporting API

        start = time.perf_counter()

        reporting = get_internal_api(
            "/reporting/health"
        )

        reporting_available = (

            reporting is not None

            and reporting.get("status") == "available"

            and reporting.get("configured_model")
                == EXPECTED_MODEL

            and reporting.get("analyst_review_required")
                is True

        )

        services.append(

            service_result(
                "AI Reporting API",
                (
                    "available"
                    if reporting_available
                    else "unavailable"
                ),
                (
                    "Reporting API is responding with the expected configuration."
                    if reporting_available
                    else "Reporting API or expected configuration is unavailable."
                ),
                elapsed_ms(start),
            )

        )

        available = sum(

            item["status"] == "available"

            for item in services

        )

        unavailable = sum(

            item["status"] == "unavailable"

            for item in services

        )

        unknown = sum(

            item["status"] == "unknown"

            for item in services

        )

        return {

            "overall_status": (
                "healthy"
                if available == len(services)
                else "degraded"
            ),

            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "gateway_uptime_seconds": int(
                time.monotonic() - STARTED_AT
            ),

            "summary": {

                "total": len(services),

                "available": available,

                "unavailable": unavailable,

                "unknown": unknown,

            },

            "services": services,

        }

    return router
