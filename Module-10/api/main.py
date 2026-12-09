from importlib import import_module
from fastapi import Depends
import hashlib
import io
import time
import threading
from collections import defaultdict, deque
from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Security,
    Request
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pathlib import Path
import math
import os
import secrets

import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import APIKeyHeader

from pydantic import BaseModel, ConfigDict, Field

# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="SentinelAI Threat Detection API",
    description="Machine learning API for network threat detection.",
    version="1.0.0"
)

# --------------------------------------------------
# CUSTOM VALIDATION ERROR HANDLER
# --------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):

    sanitized_errors = []

    for error in exc.errors():

        sanitized_errors.append({
            "location": error.get("loc"),
            "message": error.get("msg"),
            "type": error.get("type")
        })

    return JSONResponse(
        status_code=422,
        content={
            "message": "Request validation failed.",
            "errors": sanitized_errors
        }
    )

API_KEY = os.getenv("SENTINELAI_API_KEY")

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def verify_api_key(api_key: str = Security(api_key_header)):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="API authentication is not configured."
        )

    if not api_key or not secrets.compare_digest(api_key, API_KEY):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )

    return True

# --------------------------------------------------
# REQUEST BODY SIZE PROTECTION
# --------------------------------------------------

MAX_REQUEST_SIZE = 2 * 1024 * 1024  # 2 MB



# --------------------------------------------------
# REQUEST BODY SIZE PROTECTION
# --------------------------------------------------

MAX_REQUEST_SIZE = 2 * 1024 * 1024  # 2 MB


class RequestSizeLimitMiddleware:

    def __init__(self, app, max_body_size):
        self.app = app
        self.max_body_size = max_body_size

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")

        # Reject requests exceeding the limit based on Content-Length.
        if content_length:
            try:
                declared_size = int(content_length)
            except ValueError:
                await self.send_error(send, 400, "Invalid Content-Length header.")
                return

            if declared_size < 0:
                await self.send_error(send, 400, "Invalid Content-Length header.")
                return

            if declared_size > self.max_body_size:
                await self.send_error(send, 413, "Request body exceeds the 2 MB limit.")
                return

        # Read and measure the actual body.
        # This also handles requests without Content-Length.
        body = bytearray()

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            if message["type"] != "http.request":
                continue

            body.extend(message.get("body", b""))

            if len(body) > self.max_body_size:
                await self.send_error(
                    send,
                    413,
                    "Request body exceeds the 2 MB limit."
                )
                return

            if not message.get("more_body", False):
                break

        # Replay the buffered body so FastAPI can process it normally.
        replayed = False

        async def receive_with_body():

            nonlocal replayed

            if not replayed:
                replayed = True

                return {
                    "type": "http.request",
                    "body": bytes(body),
                    "more_body": False
                }

            return await receive()

        await self.app(scope, receive_with_body, send)

    async def send_error(self, send, status_code, message):

        body = (
            '{"detail":"' + message + '"}'
        ).encode("utf-8")

        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode())
            ]
        })

        await send({
            "type": "http.response.body",
            "body": body
        })


# Register middleware
app.add_middleware(
    RequestSizeLimitMiddleware,
    max_body_size=MAX_REQUEST_SIZE
)


# --------------------------------------------------
# RATE LIMITING PROTECTION
# --------------------------------------------------

RATE_LIMIT = 30
RATE_LIMIT_WINDOW = 60  # seconds



# --------------------------------------------------
# RATE LIMITING PROTECTION
# --------------------------------------------------

RATE_LIMIT = 30
RATE_LIMIT_WINDOW = 60
MAX_TRACKED_IPS = 10000


class RateLimitMiddleware:

    def __init__(self, app, max_requests, window_seconds):
        self.app = app
        self.max_requests = max_requests
        self.window_seconds = window_seconds

        self.request_history = {}
        self.lock = threading.Lock()
        self.last_cleanup = time.monotonic()

    def cleanup_expired(self, current_time):

        for ip in list(self.request_history.keys()):

            requests = self.request_history[ip]

            while (
                requests
                and current_time - requests[0] >= self.window_seconds
            ):
                requests.popleft()

            if not requests:
                del self.request_history[ip]

    async def send_error(self, send, status_code, message, retry_after=None):

        body = (
            '{"detail":"' + message + '"}'
        ).encode("utf-8")

        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode())
        ]

        if retry_after is not None:
            headers.append(
                (b"retry-after", str(retry_after).encode())
            )

        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": headers
        })

        await send({
            "type": "http.response.body",
            "body": body
        })

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")

        protected_paths = {
            "/predict",
            "/predict/batch"
        }

        if method != "POST" or path not in protected_paths:
            await self.app(scope, receive, send)
            return

        # STEP 1: Authenticate before rate limiting.
        if not API_KEY:
            await self.send_error(
                send,
                503,
                "API authentication is not configured."
            )
            return

        headers = dict(scope.get("headers", []))

        supplied_api_key = headers.get(
            b"x-api-key", b""
        ).decode("latin-1")

        if not supplied_api_key or not secrets.compare_digest(
            supplied_api_key, API_KEY
        ):
            await self.send_error(
                send,
                401,
                "Invalid or missing API key."
            )
            return

        # STEP 2: Identify the client.
        client = scope.get("client")
        client_ip = client[0] if client else "unknown"

        current_time = time.monotonic()

        rejection_status = None
        rejection_message = None
        retry_after = None

        # STEP 3: Maintain bounded request history.
        with self.lock:

            # Periodically remove expired IP entries.
            if current_time - self.last_cleanup >= self.window_seconds:
                self.cleanup_expired(current_time)
                self.last_cleanup = current_time

            requests = self.request_history.get(client_ip)

            if requests is None:

                # If tracking is full, clean expired entries again.
                if len(self.request_history) >= MAX_TRACKED_IPS:
                    self.cleanup_expired(current_time)
                    self.last_cleanup = current_time

                # Do not allow unlimited IP tracking.
                if len(self.request_history) >= MAX_TRACKED_IPS:
                    rejection_status = 503
                    rejection_message = (
                        "Rate limiter capacity reached. Try again later."
                    )
                else:
                    requests = deque()
                    self.request_history[client_ip] = requests

            if rejection_status is None:

                # Remove expired requests for this IP.
                while (
                    requests
                    and current_time - requests[0] >= self.window_seconds
                ):
                    requests.popleft()

                if len(requests) >= self.max_requests:

                    retry_after = max(
                        1,
                        int(
                            self.window_seconds
                            - (current_time - requests[0])
                        ) + 1
                    )

                    rejection_status = 429
                    rejection_message = (
                        "Rate limit exceeded. Try again later."
                    )

                else:
                    requests.append(current_time)

        # STEP 4: Send rejection outside the lock.
        if rejection_status is not None:
            await self.send_error(
                send,
                rejection_status,
                rejection_message,
                retry_after
            )
            return

        # STEP 5: Continue to FastAPI.
        await self.app(scope, receive, send)


# Register rate-limiting middleware.
app.add_middleware(
    RateLimitMiddleware,
    max_requests=RATE_LIMIT,
    window_seconds=RATE_LIMIT_WINDOW
)

# --------------------------------------------------
# 2. LOAD THE EXISTING MODULE 7 MODEL
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    PROJECT_ROOT
    / "Module-7"
    / "models"
    / "final_threat_detection_model.pkl"
)
EXPECTED_MODEL_SHA256 = ("523d4f6aafe5242b55a38e4500951f3b35b1f5eae7d722dd7f5215d2c7b85724")
#EXPECTED_MODEL_SHA256 = "0" * 64
model = None
FEATURE_COLUMNS = []
THRESHOLD = None
MODEL_LOAD_ERROR = None


try:
    # Verify that the model file exists.
    if not MODEL_PATH.is_file():
        raise FileNotFoundError("Model artifact not found.")

    # Read the model artifact.
    model_bytes = MODEL_PATH.read_bytes()

    # Calculate SHA-256 fingerprint.
    actual_hash = hashlib.sha256(model_bytes).hexdigest()

    # Verify model integrity before deserialization.
    if not secrets.compare_digest(
        actual_hash,
        EXPECTED_MODEL_SHA256
    ):
        raise ValueError(
            "Model integrity verification failed. "
            "SHA-256 hash mismatch."
        )

    print("Model integrity verification passed.")

    # Load the exact bytes that were verified.
    bundle = joblib.load(io.BytesIO(model_bytes))

    model = bundle["model"]
    FEATURE_COLUMNS = list(bundle["feature_columns"])
    THRESHOLD = float(bundle["threshold"])

    if len(FEATURE_COLUMNS) != 194:
        raise ValueError("Expected exactly 194 model features.")

    if not 0 <= THRESHOLD <= 1:
        raise ValueError("Invalid model threshold.")

    if 1 not in model.classes_:
        raise ValueError("Model does not contain attack class 1.")

    if len(FEATURE_COLUMNS) != len(set(FEATURE_COLUMNS)):
        raise ValueError("Duplicate feature names found.")

    print("SentinelAI model loaded successfully.")
    print("Model:", type(model).__name__)
    print("Features:", len(FEATURE_COLUMNS))
    print("Threshold:", THRESHOLD)

except Exception as error:
    model = None
    MODEL_LOAD_ERROR = str(error)
    print("MODEL LOADING FAILED:", MODEL_LOAD_ERROR)

except Exception as error:
    MODEL_LOAD_ERROR = str(error)
    print("MODEL LOADING FAILED:", MODEL_LOAD_ERROR)


# --------------------------------------------------
# 3. REQUEST VALIDATION
# --------------------------------------------------

class PredictionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    features: dict[str, float] = Field(
        ...,
        description="Network traffic features containing all 194 model inputs."
    )


# --------------------------------------------------
# 4. HEALTH ENDPOINT
# --------------------------------------------------

@app.get("/health")
def health_check():

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Threat detection model is unavailable."
        )

    return {
        "status": "healthy",
        "service": "SentinelAI Threat Detection API",
        "model_loaded": True,
        "model_type": type(model).__name__,
        "feature_count": len(FEATURE_COLUMNS)
    }


# --------------------------------------------------
# 5. SINGLE PREDICTION ENDPOINT
# --------------------------------------------------

@app.post("/predict", dependencies=[Depends(verify_api_key)])
def predict(request: PredictionRequest):

    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Prediction service is unavailable."
        )

    features = request.features

    # Check required features
    missing_features = set(FEATURE_COLUMNS) - set(features.keys())

    # Reject unexpected features
    extra_features = set(features.keys()) - set(FEATURE_COLUMNS)

    if missing_features or extra_features:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Invalid feature set.",
                "missing_features": sorted(missing_features),
                "extra_features": sorted(extra_features)
            }
        )

    # Reject infinite and NaN values
    if not all(math.isfinite(value) for value in features.values()):
        raise HTTPException(
            status_code=422,
            detail="All feature values must be finite numbers."
        )

    try:
        # Preserve the exact feature order used during training
        input_data = pd.DataFrame(
            [features],
            columns=FEATURE_COLUMNS
        )

        # Obtain probability for each model class
        probabilities = model.predict_proba(input_data)[0]

        attack_index = list(model.classes_).index(1)
        attack_probability = float(probabilities[attack_index])

        # Apply the original Module 7 threshold
        prediction = int(attack_probability >= THRESHOLD)

        label = "Attack" if prediction == 1 else "Normal"

        return {
            "prediction": prediction,
            "label": label,
            "attack_probability": round(attack_probability, 6),
            "normal_probability": round(1 - attack_probability, 6),
            "threshold": THRESHOLD,
            "status": "Threat detected" if prediction == 1 else "No threat detected"
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Prediction processing failed."
        )


# ==========================================
# BATCH PREDICTION REQUEST MODEL
# ==========================================

class BatchPredictionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    records: list[dict[str, float]] = Field(
        min_length=1,
        max_length=100
    )


# ==========================================
# BATCH PREDICTION ENDPOINT
# ==========================================

@app.post("/predict/batch", dependencies=[Depends(verify_api_key)])
def predict_batch(request: BatchPredictionRequest):

    # Check model availability
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Prediction model is not available."
        )

    validated_records = []
    validation_errors = []

    # Validate every record
    for index, record in enumerate(request.records):

        missing_features = sorted(
            set(FEATURE_COLUMNS) - set(record.keys())
        )

        extra_features = sorted(
            set(record.keys()) - set(FEATURE_COLUMNS)
        )

        invalid_values = [
            feature
            for feature, value in record.items()
            if not math.isfinite(value)
        ]

        if missing_features or extra_features or invalid_values:
            validation_errors.append({
                "record_index": index,
                "missing_features": missing_features,
                "extra_features": extra_features,
                "invalid_values": invalid_values
            })
        else:
            validated_records.append(record)

    # Reject the entire batch if any record is invalid
    if validation_errors:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Batch validation failed.",
                "errors": validation_errors
            }
        )

    try:
        # Preserve the exact model feature order
        input_data = pd.DataFrame(
            validated_records,
            columns=FEATURE_COLUMNS
        )

        # Run batch inference
        probabilities = model.predict_proba(input_data)

        attack_index = list(model.classes_).index(1)

        results = []

        for index, probability_row in enumerate(probabilities):

            attack_probability = float(
                probability_row[attack_index]
            )

            normal_probability = 1.0 - attack_probability

            prediction = int(
                attack_probability >= THRESHOLD
            )

            results.append({
                "record_index": index,
                "prediction": prediction,
                "label": "Attack" if prediction == 1 else "Normal",
                "attack_probability": round(
                    attack_probability, 6
                ),
                "normal_probability": round(
                    normal_probability, 6
                ),
                "threshold": THRESHOLD,
                "status": (
                    "Threat detected"
                    if prediction == 1
                    else "No threat detected"
                )
            })

        return {
            "total_records": len(results),
            "successful_predictions": len(results),
            "results": results
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Batch prediction failed."
        )

# --------------------------------------------------
# MODULE 12 - AI INCIDENT REPORTING INTEGRATION
# --------------------------------------------------

reporting_module = import_module(
    "Module-12.api.reporting"
)

app.include_router(
    reporting_module.router,
    dependencies=[Depends(verify_api_key)]
)