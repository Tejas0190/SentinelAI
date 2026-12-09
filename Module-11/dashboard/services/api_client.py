
import logging
import requests

from config import (
    API_HEALTH_ENDPOINT,
    API_PREDICT_ENDPOINT,
    API_BATCH_ENDPOINT,
    API_TIMEOUT,
    API_REPORTING_HEALTH_ENDPOINT,
    API_REPORTING_ALERTS_ENDPOINT,
    API_REPORTING_GENERATE_ENDPOINT,
    API_REPORTING_TIMEOUT
)


logger = logging.getLogger(__name__)


# --------------------------------------------------
# API ERROR HANDLING
# --------------------------------------------------

class SentinelAPIError(requests.exceptions.RequestException):

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def handle_api_response(response):

    status_code = response.status_code

    error_messages = {
        400: "Invalid API request.",
        401: "API authentication failed.",
        403: "Access denied.",
        404: "API endpoint not found.",
        413: "Request exceeds the allowed size limit.",
        422: "Input validation failed. Check the supplied features.",
        429: "Rate limit exceeded. Please try again later.",
        500: "The detection service encountered an internal error.",
        502: (
    "The service could not return a valid response. "
    "Please try again."
),
        503: "The detection service is unavailable.",
        504: "The detection service did not respond in time."
    }

    if not 200 <= status_code < 300:

        message = error_messages.get(
            status_code,
            "An unexpected API error occurred."
        )

        if status_code == 429:

            retry_after = response.headers.get("Retry-After", "")

            if retry_after.isascii() and retry_after.isdigit():
                message = (
                    f"Rate limit exceeded. "
                    f"Try again in {retry_after} seconds."
                )

        logger.warning(
            "SentinelAI API returned HTTP %s",
            status_code
        )

        raise SentinelAPIError(
            message,
            status_code=status_code
        )

    try:
        result = response.json()

    except ValueError:
        raise SentinelAPIError(
            "The detection service returned an invalid response."
        ) from None

    if not isinstance(result, dict):
        raise SentinelAPIError(
            "The detection service returned an unexpected response."
        )

    return result


# --------------------------------------------------
# CENTRALIZED API REQUEST
# --------------------------------------------------

def make_api_request(
    method,
    endpoint,
    timeout=API_TIMEOUT,
    **kwargs
):

    try:

        response = requests.request(
            method=method,
            url=endpoint,
            timeout=timeout,
            allow_redirects=False,
            **kwargs
        )

    except requests.exceptions.Timeout:

        logger.warning("SentinelAI API request timed out.")

        raise SentinelAPIError(
            "The detection service request timed out."
        ) from None

    except requests.exceptions.ConnectionError:

        logger.warning("SentinelAI API connection failed.")

        raise SentinelAPIError(
            "Unable to connect to the detection service."
        ) from None

    except requests.exceptions.RequestException:

        logger.warning("SentinelAI API request failed.")

        raise SentinelAPIError(
            "Unable to complete the API request."
        ) from None

    return handle_api_response(response)


# --------------------------------------------------
# API HEALTH CHECK
# --------------------------------------------------

def check_api_health():

    try:

        return make_api_request(
            "GET",
            API_HEALTH_ENDPOINT
        )

    except SentinelAPIError as error:

        return {
            "status": "unavailable",
            "error": str(error)
        }


# --------------------------------------------------
# SINGLE THREAT PREDICTION
# --------------------------------------------------

def predict_single(features, api_key):

    return make_api_request(
        "POST",
        API_PREDICT_ENDPOINT,
        json={"features": features},
        headers={"X-API-Key": api_key}
    )


# --------------------------------------------------
# BATCH THREAT PREDICTION
# --------------------------------------------------

def predict_batch(records, api_key):

    return make_api_request(
        "POST",
        API_BATCH_ENDPOINT,
        json={"records": records},
        headers={"X-API-Key": api_key}
    )

# --------------------------------------------------
# MODULE 12 - AI REPORTING HEALTH CHECK
# --------------------------------------------------

def check_reporting_health(api_key):

    try:

        return make_api_request(
            "GET",
            API_REPORTING_HEALTH_ENDPOINT,
            headers={
                "X-API-Key": api_key
            }
        )

    except SentinelAPIError as error:

        return {
            "status": "unavailable",
            "error": str(error)
        }


# --------------------------------------------------
# RETRIEVE AVAILABLE REPORTING ALERTS
# --------------------------------------------------

def get_reporting_alerts(api_key):

    return make_api_request(
        "GET",
        API_REPORTING_ALERTS_ENDPOINT,
        headers={
            "X-API-Key": api_key
        }
    )


# --------------------------------------------------
# GENERATE AI INCIDENT REPORT
# --------------------------------------------------

def generate_ai_incident_report(alert_id, api_key):

    if (
        type(alert_id) is not int
        or alert_id <= 0
        or alert_id > 9223372036854775807
    ):

        raise SentinelAPIError(
            "Invalid incident alert ID."
        )

    endpoint = API_REPORTING_GENERATE_ENDPOINT.format(
        alert_id=alert_id
    )

    return make_api_request(
        "POST",
        endpoint,
        timeout=API_REPORTING_TIMEOUT,
        headers={
            "X-API-Key": api_key
        }
    )
