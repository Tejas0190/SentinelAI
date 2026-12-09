API_BASE_URL = "http://127.0.0.1:8000"

API_HEALTH_ENDPOINT = f"{API_BASE_URL}/health"
API_PREDICT_ENDPOINT = f"{API_BASE_URL}/predict"
API_BATCH_ENDPOINT = f"{API_BASE_URL}/predict/batch"

API_TIMEOUT = 15

# --------------------------------------------------
# MODULE 12 - AI INCIDENT REPORTING CONFIGURATION
# --------------------------------------------------

API_REPORTING_HEALTH_ENDPOINT = (
    f"{API_BASE_URL}/reporting/health"
)

API_REPORTING_ALERTS_ENDPOINT = (
    f"{API_BASE_URL}/reporting/alerts"
)

API_REPORTING_GENERATE_ENDPOINT = (
    f"{API_BASE_URL}/reporting/alerts/"
    "{{alert_id}}/report"
)

API_REPORTING_GENERATE_ENDPOINT = (
    f"{API_BASE_URL}/reporting/alerts/"
    "{alert_id}/report"
)

API_REPORTING_TIMEOUT = 210