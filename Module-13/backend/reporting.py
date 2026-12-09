
import json

import requests

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
)


# ==================================================
# REPORTING CONFIGURATION
# ==================================================

REPORT_TIMEOUT = 210

MAX_RESPONSE_SIZE = 512 * 1024


# ==================================================
# INTERNAL REPORTING API CLIENT
# ==================================================

def call_reporting_api(
    base_url,
    api_key,
    endpoint,
    method="GET",
):

    try:

        with requests.Session() as client:

            client.trust_env = False

            with client.request(

                method=method,

                url=f"{base_url}{endpoint}",

                headers={
                    "X-API-Key": api_key,
                    "Accept": "application/json",
                },

                timeout=(
                    3,
                    REPORT_TIMEOUT
                    if method == "POST"
                    else 5,
                ),

                allow_redirects=False,

                stream=True,

            ) as response:

                status_code = response.status_code

                if status_code == 404:

                    raise HTTPException(
                        status_code=404,
                        detail="Security alert not found.",
                    )

                if status_code == 422:

                    raise HTTPException(
                        status_code=422,
                        detail="Alert evidence is invalid or incomplete.",
                    )

                if status_code == 429:

                    raise HTTPException(
                        status_code=429,
                        detail=(
                            "Reporting engine is busy or its "
                            "rate limit has been reached. "
                            "Please try again later."
                        ),
                        headers={
                            "Retry-After": response.headers.get(
                                "Retry-After", "60"
                            )
                        },
                    )

                if status_code == 503:

                    raise HTTPException(
                        status_code=503,
                        detail="AI reporting service is unavailable.",
                    )

                if status_code != 200:

                    raise HTTPException(
                        status_code=502,
                        detail=(
                            "The reporting engine could not "
                            "produce a validated report."
                        ),
                    )

                content = bytearray()

                for chunk in response.iter_content(
                    chunk_size=8192
                ):

                    if (
                        len(content) + len(chunk)
                        > MAX_RESPONSE_SIZE
                    ):

                        raise HTTPException(
                            status_code=502,
                            detail="Reporting response is too large.",
                        )

                    content.extend(chunk)

                result = json.loads(content)

                if not isinstance(result, dict):

                    raise ValueError(
                        "Invalid reporting response."
                    )

                return result

    except requests.Timeout:

        raise HTTPException(
            status_code=504,
            detail="AI reporting request timed out.",
        ) from None

    except requests.RequestException:

        raise HTTPException(
            status_code=503,
            detail="Unable to reach the reporting engine.",
        ) from None

    except (ValueError, RecursionError):

        raise HTTPException(
            status_code=502,
            detail="Invalid AI reporting response.",
        ) from None


# ==================================================
# REPORTING ROUTER
# ==================================================

def create_reporting_router(
    require_session,
    base_url,
    api_key,
):

    router = APIRouter(

        prefix="/api/reporting",

        dependencies=[
            Depends(require_session)
        ],

    )


    # ==============================================
    # REPORTING ENGINE HEALTH
    # ==============================================

    @router.get("/health")
    def reporting_health():

        return call_reporting_api(

            base_url,

            api_key,

            "/reporting/health",

        )


    # ==============================================
    # GENERATE INCIDENT REPORT
    # ==============================================

    @router.post("/alerts/{alert_id}/report")
    def generate_report(

        alert_id: int = Path(
            ...,
            ge=1,
            le=9223372036854775807,
        ),

    ):

        response = call_reporting_api(

            base_url,

            api_key,

            f"/reporting/alerts/{alert_id}/report",

            method="POST",

        )

        report = response.get("report")

        if (
            response.get("status") != "success"
            or response.get("alert_id") != alert_id
            or not isinstance(report, dict)
            or report.get("analyst_review_required")
                is not True
        ):

            raise HTTPException(
                status_code=502,
                detail="Incident report failed validation.",
            )

        evidence = report.get(
            "authoritative_evidence"
        )

        if not isinstance(evidence, dict):

            raise HTTPException(
                status_code=502,
                detail="Incident evidence is unavailable.",
            )

        incident = evidence.get("incident")

        if (
            not isinstance(incident, dict)
            or incident.get("alert_id") != alert_id
        ):

            raise HTTPException(
                status_code=502,
                detail="Incident evidence does not match the selected alert.",
            )

        required_fields = {

            "report_version",
            "generated_at",
            "report_status",
            "validation_status",
            "authoritative_evidence",
            "ai_analysis",
            "review_warnings",
            "remediation_policy",
            "performance_metrics",
            "analyst_review_required",

        }

        if not required_fields.issubset(report):

            raise HTTPException(
                status_code=502,
                detail="Incomplete incident report.",
            )

        return response

    return router
