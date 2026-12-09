
import logging
import sqlite3
import threading
import time
import math

from collections import deque

from fastapi import (
    APIRouter,
    HTTPException,
    Response,
    Path as APIPath
)

from ..services.evidence_extractor import (
    get_available_alerts
)

from ..services.ollama_client import (
    check_ollama_health,
    OllamaClientError
)

from ..services.report_validator import (
    generate_validated_report,
    ReportValidationError
)


logger = logging.getLogger(__name__)


# --------------------------------------------------
# REPORTING API CONFIGURATION
# --------------------------------------------------

router = APIRouter(
    prefix="/reporting",
    tags=["AI Incident Reporting"]
)


# Allow only one report generation at a time
# within the current API worker.

REPORT_GENERATION_LOCK = threading.Lock()

# --------------------------------------------------
# REPORT GENERATION RATE LIMITING
# --------------------------------------------------

REPORT_RATE_LIMIT = 3

REPORT_RATE_WINDOW = 60

REPORT_REQUEST_TIMESTAMPS = deque()


def enforce_report_rate_limit():

    current_time = time.monotonic()

    # Remove expired request timestamps.

    while (
        REPORT_REQUEST_TIMESTAMPS
        and current_time - REPORT_REQUEST_TIMESTAMPS[0]
        >= REPORT_RATE_WINDOW
    ):

        REPORT_REQUEST_TIMESTAMPS.popleft()

    # Reject requests exceeding the allowed limit.

    if len(REPORT_REQUEST_TIMESTAMPS) >= REPORT_RATE_LIMIT:

        retry_after = max(
            1,
            math.ceil(
                REPORT_RATE_WINDOW
                - (
                    current_time
                    - REPORT_REQUEST_TIMESTAMPS[0]
                )
            )
        )

        raise HTTPException(
            status_code=429,
            detail="Report generation rate limit exceeded.",
            headers={
                "Retry-After": str(retry_after)
            }
        )

    REPORT_REQUEST_TIMESTAMPS.append(current_time)
# --------------------------------------------------
# OLLAMA HEALTH ENDPOINT
# --------------------------------------------------

@router.get("/health")
def reporting_health(response: Response):

    response.headers["Cache-Control"] = "no-store"

    health = check_ollama_health()

    if health["status"] != "available":

        raise HTTPException(
            status_code=503,
            detail="Local AI reporting service is unavailable."
        )

    return {

        "status": "available",

        "service": "SentinelAI Incident Reporting",

        "ollama_version": health.get("version"),

        "configured_model": health.get(
            "configured_model"
        ),

        "analyst_review_required": True
    }


# --------------------------------------------------
# RETRIEVE AVAILABLE SECURITY ALERTS
# --------------------------------------------------

@router.get("/alerts")
def reporting_alerts(response: Response):

    response.headers["Cache-Control"] = "no-store"

    try:

        available_alerts = get_available_alerts()

        alerts = []

        for alert in available_alerts:

            alerts.append({

                "alert_id": alert["id"],

                "prediction_id": alert["prediction_id"],

                "severity": alert["severity"],

                "status": alert["status"],

                "attack_probability": (
                    alert["attack_probability"]
                ),

                "created_at": alert["created_at"]
            })

        return {

            "status": "success",

            "total_alerts": len(alerts),

            "alerts": alerts
        }

    except (sqlite3.Error, OSError):

        logger.exception(
            "Reporting database access failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Incident evidence is unavailable."
        ) from None

    except Exception:

        logger.exception(
            "Unexpected alert retrieval failure."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve reporting alerts."
        ) from None


# --------------------------------------------------
# GENERATE VALIDATED INCIDENT REPORT
# --------------------------------------------------

@router.post("/alerts/{alert_id}/report")
def generate_report(
    response: Response,
    alert_id: int = APIPath(
        ...,
        gt=0,
        le=9223372036854775807
    )
):

    response.headers["Cache-Control"] = "no-store"

    # Prevent simultaneous report generation.

    acquired = REPORT_GENERATION_LOCK.acquire(
        blocking=False
    )

    if not acquired:

        raise HTTPException(
            status_code=429,
            detail=(
                "Another incident report is being generated. "
                "Please try again later."
            )
        )

    try:

        enforce_report_rate_limit()

        final_report = generate_validated_report(
        alert_id
    )

        return {

            "status": "success",

            "alert_id": alert_id,

            "report": final_report
        }

    except ReportValidationError:

        logger.warning(
            "Generated report failed validation."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "The generated report failed validation. "
                "Please regenerate the report."
            )
        ) from None
    
    
    except HTTPException:
        raise
    
    
    except OllamaClientError:

        logger.warning(
            "Local AI report generation failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "The local AI service could not "
                "generate the incident report."
            )
        ) from None

    except ValueError as error:

        if str(error) == (
            "Alert or associated prediction not found."
        ):

            raise HTTPException(
                status_code=404,
                detail="Requested incident was not found."
            ) from None

        raise HTTPException(
            status_code=422,
            detail="Incident evidence failed validation."
        ) from None

    except (sqlite3.Error, OSError):

        logger.exception(
            "Incident evidence retrieval failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Incident evidence is unavailable."
        ) from None

    except Exception:

        logger.exception(
            "Unexpected incident reporting failure."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate incident report."
        ) from None

    finally:

        REPORT_GENERATION_LOCK.release()
