
import json
import logging

from urllib.request import (
    Request,
    build_opener,
    ProxyHandler,
    HTTPRedirectHandler
)

from urllib.error import HTTPError, URLError

if __package__:
    from .prompt_builder import build_incident_prompt
else:
    from prompt_builder import build_incident_prompt


logger = logging.getLogger(__name__)


# --------------------------------------------------
# OLLAMA CONFIGURATION
# --------------------------------------------------

OLLAMA_BASE_URL = "http://127.0.0.1:11434"

OLLAMA_GENERATE_ENDPOINT = (
    f"{OLLAMA_BASE_URL}/api/generate"
)

OLLAMA_VERSION_ENDPOINT = (
    f"{OLLAMA_BASE_URL}/api/version"
)

MODEL_NAME = "qwen3:4b"

REQUEST_TIMEOUT = 180

TEMPERATURE = 0.1

CONTEXT_WINDOW = 2048

MAX_OUTPUT_TOKENS = 768

MAX_RESPONSE_BYTES = 256 * 1024

KEEP_ALIVE = "5m"


# --------------------------------------------------
# CUSTOM ERROR CLASS
# --------------------------------------------------

class OllamaClientError(Exception):
    pass


# --------------------------------------------------
# PREVENT AUTOMATIC HTTP REDIRECTS
# --------------------------------------------------

class NoRedirectHandler(HTTPRedirectHandler):

    def redirect_request(
        self,
        req,
        fp,
        code,
        msg,
        headers,
        newurl
    ):
        return None


# Disable proxy usage and automatic redirects.
# Incident evidence must remain within the local API.

HTTP_CLIENT = build_opener(
    ProxyHandler({}),
    NoRedirectHandler()
)


# --------------------------------------------------
# STRICT JSON HANDLING
# --------------------------------------------------

def reject_invalid_json_constant(value):

    raise ValueError(
        "Non-standard JSON numeric constant."
    )


def reject_duplicate_json_keys(pairs):

    result = {}

    for key, value in pairs:

        if key in result:
            raise ValueError("Duplicate JSON key.")

        result[key] = value

    return result


def parse_json_object(raw_data):

    result = json.loads(
        raw_data,
        parse_constant=reject_invalid_json_constant,
        object_pairs_hook=reject_duplicate_json_keys
    )

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object.")

    return result


# --------------------------------------------------
# CENTRALIZED OLLAMA API COMMUNICATION
# --------------------------------------------------

def make_ollama_request(endpoint, payload=None):

    try:

        if payload is None:

            request = Request(
                endpoint,
                method="GET"
            )

        else:

            request_data = json.dumps(
                payload,
                ensure_ascii=False,
                allow_nan=False
            ).encode("utf-8")

            request = Request(
                endpoint,
                data=request_data,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                method="POST"
            )

        with HTTP_CLIENT.open(
            request,
            timeout=REQUEST_TIMEOUT
        ) as response:

            response_data = response.read(
                MAX_RESPONSE_BYTES + 1
            )

        if len(response_data) > MAX_RESPONSE_BYTES:

            raise OllamaClientError(
                "Ollama response exceeds the allowed size."
            )

        return parse_json_object(response_data)

    except HTTPError as error:

        logger.warning(
            "Ollama returned HTTP %s",
            error.code
        )

        if error.code == 404:

            message = (
                "The requested Ollama model or endpoint "
                "was not found."
            )

        elif error.code == 503:

            message = (
                "The local AI service is temporarily unavailable."
            )

        else:

            message = (
                "The local AI service could not "
                "complete the request."
            )

        raise OllamaClientError(message) from None

    except TimeoutError:

        logger.warning("Ollama request timed out.")

        raise OllamaClientError(
            "AI report generation timed out."
        ) from None

    except URLError as error:

        if isinstance(error.reason, TimeoutError):

            raise OllamaClientError(
                "AI report generation timed out."
            ) from None

        logger.warning("Ollama connection failed.")

        raise OllamaClientError(
            "Unable to connect to the local Ollama service."
        ) from None

    except (ValueError, UnicodeError):

        logger.warning("Invalid Ollama JSON data.")

        raise OllamaClientError(
            "Invalid JSON data encountered during "
            "AI service communication."
        ) from None

    except OSError:

        logger.warning("Ollama communication failed.")

        raise OllamaClientError(
            "Communication with the local AI service failed."
        ) from None


# --------------------------------------------------
# OLLAMA HEALTH CHECK
# --------------------------------------------------

def check_ollama_health():

    try:

        response = make_ollama_request(
            OLLAMA_VERSION_ENDPOINT
        )

        return {
            "status": "available",
            "version": response.get("version", "Unknown"),
            "configured_model": MODEL_NAME
        }

    except OllamaClientError as error:

        return {
            "status": "unavailable",
            "error": str(error)
        }


# --------------------------------------------------
# GENERATE AI INCIDENT ANALYSIS
# --------------------------------------------------

def generate_incident_analysis(evidence):

    # Build sanitized evidence and secure prompts.

    prompt_data = build_incident_prompt(evidence)

    payload = {

        "model": MODEL_NAME,

        "system": prompt_data["system"],

        "prompt": prompt_data["prompt"],

        "format": prompt_data["format"],

        "stream": False,

        "think": False,

        "keep_alive": KEEP_ALIVE,

        "options": {

            "temperature": TEMPERATURE,

            "num_ctx": CONTEXT_WINDOW,

            "num_predict": MAX_OUTPUT_TOKENS
        }
    }

    response = make_ollama_request(
        OLLAMA_GENERATE_ENDPOINT,
        payload
    )

    if response.get("done") is not True:

        raise OllamaClientError(
            "AI report generation did not complete."
        )

    if response.get("done_reason") == "length":

        raise OllamaClientError(
            "AI report exceeded the output token limit."
        )

    raw_report = response.get("response")

    if (
        not isinstance(raw_report, str)
        or not raw_report.strip()
    ):

        raise OllamaClientError(
            "The AI model returned an empty report."
        )

    # Parse the generated JSON report.

    try:

        generated_report = parse_json_object(
            raw_report
        )

    except (ValueError, UnicodeError):

        raise OllamaClientError(
            "The AI model returned an invalid JSON report."
        ) from None

    # Collect performance metrics.

    total_duration = response.get(
        "total_duration", 0
    ) or 0

    eval_duration = response.get(
        "eval_duration", 0
    ) or 0

    eval_count = response.get(
        "eval_count", 0
    ) or 0

    tokens_per_second = (

        round(
            eval_count /
            (eval_duration / 1_000_000_000),
            2
        )

        if eval_duration > 0
        else 0
    )

    metrics = {

        "model": response.get("model", MODEL_NAME),

        "completed": True,

        "thinking_present": bool(
            response.get("thinking")
        ),

        "total_duration_seconds": round(
            total_duration / 1_000_000_000,
            2
        ),

        "prompt_tokens": response.get(
            "prompt_eval_count", 0
        ),

        "generated_tokens": eval_count,

        "tokens_per_second": tokens_per_second
    }

    return {

        "status": "generated",

        "report": generated_report,

        "sanitized_evidence": (
            prompt_data["sanitized_evidence"]
        ),

        "performance_metrics": metrics,

        "validation_status": "pending",

        "analyst_review_required": True
    }


# --------------------------------------------------
# STANDALONE OLLAMA CLIENT TEST
# --------------------------------------------------

if __name__ == "__main__":

    from evidence_extractor import (
        get_available_alerts,
        extract_incident_evidence
    )

    print("=" * 60)
    print("SENTINELAI AI INCIDENT REPORTING ENGINE")
    print("=" * 60)

    print("\nOLLAMA HEALTH CHECK:\n")

    health = check_ollama_health()

    print(
        json.dumps(
            health,
            indent=4
        )
    )

    if health["status"] != "available":

        print("\nOllama service is unavailable.")
        raise SystemExit(1)

    alerts = get_available_alerts()

    if not alerts:

        print("\nNo security alerts available.")
        raise SystemExit(0)

    selected_alert_id = alerts[0]["id"]

    print(
        "\nSELECTED ALERT ID:",
        selected_alert_id
    )

    evidence = extract_incident_evidence(
        selected_alert_id
    )

    print(
        "\nGenerating AI incident report. "
        "This may take some time..."
    )

    try:

        result = generate_incident_analysis(
            evidence
        )

        print("\nGENERATED INCIDENT REPORT:\n")

        print(
            json.dumps(
                result["report"],
                indent=4,
                ensure_ascii=False
            )
        )

        print("\nPERFORMANCE METRICS:\n")

        print(
            json.dumps(
                result["performance_metrics"],
                indent=4
            )
        )

        print(
            "\nVALIDATION STATUS:",
            result["validation_status"]
        )

        print(
            "\nAI incident report generated successfully."
        )

        print(
            "Report requires validation and analyst review."
        )

    except OllamaClientError as error:

        print("\nREPORT GENERATION FAILED:")
        print(str(error))

        raise SystemExit(1)
