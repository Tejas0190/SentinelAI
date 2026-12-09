
import csv
import io
import json
import math
import sqlite3

from pathlib import Path
from datetime import datetime
from contextlib import closing

import requests

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Query,
)

from starlette.concurrency import run_in_threadpool


# ==================================================
# CONFIGURATION
# ==================================================

MAX_FILE_SIZE = 2 * 1024 * 1024

MAX_BATCH_RECORDS = 100

FEATURE_COUNT = 194

EXPECTED_THRESHOLD = 0.4


# ==================================================
# UPLOAD VALIDATION
# ==================================================

async def read_upload(request, expected_type):

    content_type = request.headers.get(
        "content-type", ""
    ).split(";")[0].strip().lower()

    if content_type != expected_type:

        raise HTTPException(
            status_code=415,
            detail="Unsupported file format.",
        )

    content = bytearray()

    async for chunk in request.stream():

        if len(content) + len(chunk) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="File exceeds the 2 MB limit.",
            )

        content.extend(chunk)

    if not content:

        raise HTTPException(
            status_code=422,
            detail="Uploaded file is empty.",
        )

    try:

        return content.decode("utf-8-sig")

    except UnicodeDecodeError:

        raise HTTPException(
            status_code=422,
            detail="File must use UTF-8 encoding.",
        ) from None


def sanitize_filename(filename):

    filename = Path(
        filename.replace("\\", "/")
    ).name.strip()

    if not filename or any(
        ord(char) < 32 or ord(char) == 127
        for char in filename
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid filename.",
        )

    return filename[:255]


# ==================================================
# NUMERIC FEATURE VALIDATION
# ==================================================

def validate_features(features):

    if not isinstance(features, dict):

        raise ValueError(
            "Features must be a JSON object."
        )

    if len(features) != FEATURE_COUNT:

        raise ValueError(
            f"Exactly {FEATURE_COUNT} features are required."
        )

    validated = {}

    for name, value in features.items():

        if not name.strip() or len(name) > 256:

            raise ValueError("Invalid feature name.")

        if type(value) not in (int, float):

            raise ValueError(
                "All feature values must be numeric."
            )

        try:

            number = float(value)

        except (ValueError, OverflowError):

            raise ValueError(
                "Invalid numeric feature value."
            ) from None

        if not math.isfinite(number):

            raise ValueError(
                "NaN and Infinity are not permitted."
            )

        validated[name] = number

    return validated


# ==================================================
# SINGLE JSON PARSER
# ==================================================

def reject_duplicate_keys(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                "Duplicate JSON keys are not permitted."
            )

        result[key] = value

    return result


def reject_constant(value):

    raise ValueError(
        "Non-finite JSON values are not permitted."
    )


def parse_json_file(content):

    try:

        data = json.loads(
            content,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )

        if isinstance(data, dict) and "features" in data:

            if set(data) != {"features"}:

                raise ValueError(
                    "Unexpected JSON fields."
                )

            data = data["features"]

        return validate_features(data)

    except (ValueError, TypeError, RecursionError):

        raise HTTPException(
            status_code=422,
            detail=(
                "Invalid JSON. Exactly 194 unique, "
                "finite numeric features are required."
            ),
        ) from None


# ==================================================
# BATCH CSV PARSER
# ==================================================

def parse_csv_file(content):

    records = []

    try:

        reader = csv.reader(
            io.StringIO(content, newline=""),
            strict=True,
        )

        headers = next(reader, None)

        if not headers:

            raise ValueError("Missing CSV headers.")

        if len(headers) != FEATURE_COUNT:

            raise ValueError(
                "Exactly 194 feature columns are required."
            )

        if len(set(headers)) != len(headers):

            raise ValueError(
                "Duplicate columns are not permitted."
            )

        for row in reader:

            if not row:

                continue

            if len(records) >= MAX_BATCH_RECORDS:

                raise ValueError(
                    "Maximum 100 records permitted."
                )

            if len(row) != len(headers):

                raise ValueError(
                    "Inconsistent CSV column count."
                )

            features = {

                name: float(value)

                for name, value in zip(
                    headers, row
                )

            }

            records.append(
                validate_features(features)
            )

        if not records:

            raise ValueError(
                "CSV contains no records."
            )

        return records

    except (ValueError, csv.Error, OverflowError):

        raise HTTPException(
            status_code=422,
            detail=(
                "Invalid CSV. Supply 1 to 100 records "
                "with exactly 194 unique numeric "
                "feature columns."
            ),
        ) from None


# ==================================================
# ALERT SEVERITY
# ==================================================

def calculate_severity(probability):

    if probability >= 0.95:
        return "Critical"

    if probability >= 0.85:
        return "High"

    if probability >= 0.70:
        return "Medium"

    return "Low"


# ==================================================
# INTERNAL PREDICTION API
# ==================================================

def call_prediction_api(
    base_url,
    api_key,
    endpoint,
    payload,
):

    body = json.dumps(
        payload,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")

    if len(body) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Encoded prediction request is too large.",
        )

    try:

        with requests.Session() as client:

            client.trust_env = False

            response = client.post(

                f"{base_url}{endpoint}",

                headers={

                    "X-API-Key": api_key,

                    "Content-Type": "application/json",

                    "Accept": "application/json",

                },

                data=body,

                timeout=(3, 60),

                allow_redirects=False,

            )

    except requests.RequestException:

        raise HTTPException(
            status_code=503,
            detail="Detection API is unavailable.",
        ) from None

    if response.status_code == 422:

        raise HTTPException(
            status_code=422,
            detail=(
                "The supplied features do not match "
                "the detection model requirements."
            ),
        )

    if response.status_code == 429:

        raise HTTPException(
            status_code=429,
            detail="Detection rate limit reached.",
            headers={
                "Retry-After": response.headers.get(
                    "Retry-After", "60"
                )
            },
        )

    if response.status_code == 413:

        raise HTTPException(
            status_code=413,
            detail="Prediction request is too large.",
        )

    if response.status_code != 200:

        raise HTTPException(
            status_code=502,
            detail="Detection API rejected the request.",
        )

    try:

        result = response.json()

        if not isinstance(result, dict):

            raise ValueError("Invalid response.")

        return result

    except ValueError:

        raise HTTPException(
            status_code=502,
            detail="Invalid detection API response.",
        ) from None


# ==================================================
# VALIDATE MODEL OUTPUT
# ==================================================

def validate_prediction(result):

    try:

        prediction = result["prediction"]

        label = result["label"]

        status = result["status"]

        if type(prediction) is not int:

            raise ValueError()

        if prediction not in (0, 1):

            raise ValueError()

        expected_label = (
            "Attack" if prediction == 1 else "Normal"
        )

        if label != expected_label:

            raise ValueError()

        numeric_values = [

            result["attack_probability"],

            result["normal_probability"],

            result["threshold"],

        ]

        if any(
            type(value) not in (int, float)
            for value in numeric_values
        ):

            raise ValueError()

        attack, normal, threshold = map(
            float, numeric_values
        )

        if not all(
            math.isfinite(value)
            and 0 <= value <= 1
            for value in (attack, normal, threshold)
        ):

            raise ValueError()

        if abs(attack + normal - 1) > 0.000002:

            raise ValueError()

        if abs(threshold - EXPECTED_THRESHOLD) > 0.000001:

            raise ValueError()

        # Permit minor differences caused by rounding.

        if prediction == 1 and attack < threshold - 0.000001:

            raise ValueError()

        if prediction == 0 and attack > threshold + 0.000001:

            raise ValueError()

        if not isinstance(status, str) or not status:

            raise ValueError()

        record_index = result.get("record_index")

        if record_index is not None:

            if type(record_index) is not int or record_index < 0:

                raise ValueError()

        return {

            "record_index": record_index,

            "prediction": prediction,

            "label": label,

            "attack_probability": attack,

            "normal_probability": normal,

            "threshold": threshold,

            "status": status,

        }

    except (
        KeyError,
        TypeError,
        ValueError,
        OverflowError,
    ):

        raise HTTPException(
            status_code=502,
            detail="Detection result failed validation.",
        ) from None


# ==================================================
# ATOMIC PREDICTION AND ALERT STORAGE
# ==================================================

def persist_predictions(
    database_path,
    results,
    source_file,
):

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    saved_results = []

    database_uri = (
        database_path.resolve().as_uri()
        + "?mode=rw"
    )

    try:

        with closing(
            sqlite3.connect(
                database_uri,
                uri=True,
                timeout=5,
            )
        ) as connection:

            connection.execute(
                "PRAGMA foreign_keys = ON"
            )

            with connection:

                connection.execute(
                    "BEGIN IMMEDIATE"
                )

                for result in results:

                    cursor = connection.execute(
                        """
                        INSERT INTO predictions (
                            record_index,
                            prediction,
                            label,
                            attack_probability,
                            normal_probability,
                            threshold,
                            status,
                            source_file,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            result["record_index"],
                            result["prediction"],
                            result["label"],
                            result["attack_probability"],
                            result["normal_probability"],
                            result["threshold"],
                            result["status"],
                            source_file,
                            timestamp,
                        ),
                    )

                    prediction_id = cursor.lastrowid

                    alert_id = None

                    severity = None

                    if result["prediction"] == 1:

                        probability = result[
                            "attack_probability"
                        ]

                        severity = calculate_severity(
                            probability
                        )

                        title = (
                            "Potential Malicious Activity Detected"
                        )

                        description = (
                            "SentinelAI detected a potential attack. "
                            f"Attack probability: {probability * 100:.2f}%. "
                            f"Source: {source_file}."
                        )

                        alert_cursor = connection.execute(
                            """
                            INSERT INTO alerts (
                                prediction_id,
                                severity,
                                title,
                                description,
                                status,
                                source_file,
                                attack_probability,
                                created_at
                            )
                            VALUES (?, ?, ?, ?, 'New', ?, ?, ?)
                            """,
                            (
                                prediction_id,
                                severity,
                                title,
                                description,
                                source_file,
                                probability,
                                timestamp,
                            ),
                        )

                        alert_id = alert_cursor.lastrowid

                    saved_results.append({

                        **result,

                        "prediction_id": prediction_id,

                        "alert_id": alert_id,

                        "severity": severity,

                        "source_file": source_file,

                        "created_at": timestamp,

                    })

        return saved_results

    except sqlite3.Error:

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to persist detection results. "
                "The database transaction was rolled back."
            ),
        ) from None


# ==================================================
# DETECTION WORKFLOW
# ==================================================

def process_detection(
    content,
    filename,
    batch,
    base_url,
    api_key,
    database_path,
):

    filename = sanitize_filename(filename)

    if batch:

        records = parse_csv_file(content)

        response = call_prediction_api(

            base_url,

            api_key,

            "/predict/batch",

            {"records": records},

        )

        raw_results = response.get("results")

        if (
            not isinstance(raw_results, list)
            or len(raw_results) != len(records)
            or response.get("successful_predictions")
                != len(records)
        ):

            raise HTTPException(
                status_code=502,
                detail="Incomplete batch prediction response.",
            )

    else:

        features = parse_json_file(content)

        response = call_prediction_api(

            base_url,

            api_key,

            "/predict",

            {"features": features},

        )

        raw_results = [response]

    validated_results = [

        validate_prediction(result)

        for result in raw_results

    ]

    if batch:

        indices = [
            result["record_index"]
            for result in validated_results
        ]

        valid_zero_based = list(
            range(len(records))
        )

        valid_one_based = list(
            range(1, len(records) + 1)
        )

        if indices not in (
            valid_zero_based,
            valid_one_based,
        ):

            raise HTTPException(
                status_code=502,
                detail="Invalid batch record indices.",
            )

    saved_results = persist_predictions(

        database_path,

        validated_results,

        filename,

    )

    return {

        "status": "success",

        "total_records": len(saved_results),

        "detected_threats": sum(
            result["prediction"] == 1
            for result in saved_results
        ),

        "normal_records": sum(
            result["prediction"] == 0
            for result in saved_results
        ),

        "alerts_created": sum(
            result["alert_id"] is not None
            for result in saved_results
        ),

        "results": saved_results,

    }


# ==================================================
# AUTHENTICATED DETECTION ENDPOINTS
# ==================================================

def create_detection_router(
    require_session,
    base_url,
    api_key,
    database_path,
):

    router = APIRouter(

        prefix="/api/detection",

        dependencies=[
            Depends(require_session)
        ],

    )

    @router.post("/single")
    async def single_detection(

        request: Request,

        filename: str = Query(
            default="single-analysis.json",
            max_length=255,
        ),

    ):

        content = await read_upload(
            request,
            "application/json",
        )

        return await run_in_threadpool(

            process_detection,

            content,

            filename,

            False,

            base_url,

            api_key,

            database_path,

        )

    @router.post("/batch")
    async def batch_detection(

        request: Request,

        filename: str = Query(
            default="batch-analysis.csv",
            max_length=255,
        ),

    ):

        content = await read_upload(
            request,
            "text/csv",
        )

        return await run_in_threadpool(

            process_detection,

            content,

            filename,

            True,

            base_url,

            api_key,

            database_path,

        )

    return router
