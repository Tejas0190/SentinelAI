
import os
import time
import hmac
import secrets
import hashlib
import sqlite3
import threading

from pathlib import Path
from datetime import date, timedelta
from collections import deque
from contextlib import closing

import requests

from fastapi import (
    FastAPI,
    Request,
    Response,
    HTTPException,
    Depends,
)

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from pydantic import BaseModel, Field


# ==================================================
# CONFIGURATION
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "Module-11"
    / "dashboard"
    / "data"
    / "sentinelai.db"
)

API_BASE_URL = "http://127.0.0.1:8000"

FRONTEND_ORIGIN = "http://127.0.0.1:5173"

SESSION_COOKIE = "sentinelai_session"

SESSION_IDLE_TIMEOUT = 1800

SESSION_MAX_LIFETIME = 28800

MAX_SESSIONS = 64

LOGIN_ATTEMPT_LIMIT = 5

LOGIN_WINDOW = 60

PASSWORD_ITERATIONS = 600000

SEVERITIES = ("Critical", "High", "Medium", "Low")


# ==================================================
# LOAD EXISTING CREDENTIALS
# ==================================================

USERNAME = os.environ.get(
    "SENTINELAI_DASHBOARD_USERNAME", ""
)

PASSWORD_HASH = os.environ.get(
    "SENTINELAI_DASHBOARD_PASSWORD_HASH", ""
)

API_KEY = os.environ.get(
    "SENTINELAI_API_KEY", ""
)

if not all((USERNAME, PASSWORD_HASH, API_KEY)):

    raise RuntimeError(
        "Required SentinelAI environment variables are missing."
    )

try:

    salt_hex, hash_hex = PASSWORD_HASH.split(":", 1)

    PASSWORD_SALT = bytes.fromhex(salt_hex)

    EXPECTED_PASSWORD_HASH = bytes.fromhex(hash_hex)

    if (
        len(PASSWORD_SALT) != 16
        or len(EXPECTED_PASSWORD_HASH) != 32
    ):

        raise ValueError("Invalid credential format")

except ValueError:

    raise RuntimeError(
        "Invalid dashboard password hash configuration."
    ) from None


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="SentinelAI 2.0 Backend Gateway",
    version="2.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1"],
)


# ==================================================
# SECURITY MIDDLEWARE
# ==================================================

@app.middleware("http")
async def security_middleware(
    request: Request,
    call_next,
):

    if request.method in {
        "POST", "PUT", "PATCH", "DELETE"
    }:

        origin = request.headers.get("origin")

        if origin != FRONTEND_ORIGIN:

            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Request origin rejected."
                },
                headers={
                    "Cache-Control": "no-store"
                },
            )

    response = await call_next(request)

    response.headers["Cache-Control"] = "no-store"

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):

    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid request data."
        },
    )


# ==================================================
# SESSION STORAGE
# ==================================================

sessions = {}

login_attempts = deque()

security_lock = threading.Lock()


def cleanup_sessions(now):

    expired_tokens = [

        token

        for token, session in sessions.items()

        if (
            now - session["last_seen"]
            >= SESSION_IDLE_TIMEOUT

            or

            now - session["created_at"]
            >= SESSION_MAX_LIFETIME
        )

    ]

    for token in expired_tokens:

        sessions.pop(token, None)


def require_session(request: Request):

    token = request.cookies.get(SESSION_COOKIE)

    if not token:

        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    now = time.monotonic()

    with security_lock:

        cleanup_sessions(now)

        session = sessions.get(token)

        if not session:

            raise HTTPException(
                status_code=401,
                detail="Session expired or invalid.",
            )

        session["last_seen"] = now

        return session["username"]


# ==================================================
# LOGIN VALIDATION
# ==================================================

class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=256,
    )

    password: str = Field(
        min_length=1,
        max_length=1024,
    )


def verify_credentials(username, password):

    calculated_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        PASSWORD_SALT,
        PASSWORD_ITERATIONS,
    )

    valid_username = hmac.compare_digest(
        username.encode("utf-8"),
        USERNAME.encode("utf-8"),
    )

    valid_password = hmac.compare_digest(
        calculated_hash,
        EXPECTED_PASSWORD_HASH,
    )

    return valid_username and valid_password


# ==================================================
# AUTHENTICATION ENDPOINTS
# ==================================================

@app.post("/api/auth/login")
def login(
    credentials: LoginRequest,
    request: Request,
    response: Response,
):

    now = time.monotonic()

    with security_lock:

        while (
            login_attempts
            and now - login_attempts[0]
            >= LOGIN_WINDOW
        ):

            login_attempts.popleft()

        if len(login_attempts) >= LOGIN_ATTEMPT_LIMIT:

            retry_after = max(
                1,
                int(
                    LOGIN_WINDOW
                    - (now - login_attempts[0])
                ) + 1,
            )

            raise HTTPException(
                status_code=429,
                detail="Too many login attempts.",
                headers={
                    "Retry-After": str(retry_after)
                },
            )

        login_attempts.append(now)

    if not verify_credentials(
        credentials.username,
        credentials.password,
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
        )

    token = secrets.token_urlsafe(32)

    now = time.monotonic()

    with security_lock:

        cleanup_sessions(now)

        old_token = request.cookies.get(
            SESSION_COOKIE
        )

        if old_token:

            sessions.pop(old_token, None)

        if len(sessions) >= MAX_SESSIONS:

            raise HTTPException(
                status_code=503,
                detail="Session capacity reached.",
            )

        sessions[token] = {

            "username": USERNAME,

            "created_at": now,

            "last_seen": now,

        }

    response.set_cookie(

        key=SESSION_COOKIE,

        value=token,

        httponly=True,

        samesite="strict",

        secure=False,

        path="/api",

    )

    return {

        "authenticated": True,

        "username": USERNAME,

    }


@app.get("/api/auth/session")
def session_status(
    username: str = Depends(require_session),
):

    return {

        "authenticated": True,

        "username": username,

    }


@app.post("/api/auth/logout")
def logout(
    request: Request,
    response: Response,
):

    token = request.cookies.get(
        SESSION_COOKIE
    )

    with security_lock:

        if token:

            sessions.pop(token, None)

    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/api",
        httponly=True,
        samesite="strict",
    )

    return {

        "authenticated": False,

    }


# ==================================================
# INTERNAL API COMMUNICATION
# ==================================================

def get_internal_api(endpoint):

    try:

        with requests.Session() as client:

            client.trust_env = False

            response = client.get(

                f"{API_BASE_URL}{endpoint}",

                headers={
                    "X-API-Key": API_KEY
                },

                timeout=(2, 3),

                allow_redirects=False,

            )

            if response.status_code != 200:

                return None

            result = response.json()

            if not isinstance(result, dict):

                return None

            return result

    except (
        requests.RequestException,
        ValueError,
    ):

        return None


# ==================================================
# SERVICE HEALTH
# ==================================================

def get_service_health():

    detection_health = get_internal_api(
        "/health"
    )

    reporting_health = get_internal_api(
        "/reporting/health"
    )

    detection_available = (

        detection_health is not None

        and detection_health.get("status")
        == "healthy"

    )

    model_available = (

        detection_health is not None

        and detection_health.get("model_loaded")
        is True

    )

    reporting_available = (

        reporting_health is not None

        and reporting_health.get("status")
        == "available"

    )

    return {

        "detection_api": (

            "available"
            if detection_available
            else "unavailable"

        ),

        "detection_model": (

            "available"
            if model_available
            else "unavailable"

        ),

        "database": "available",

        "reporting_api": (

            "available"
            if reporting_available
            else "unavailable"

        ),

    }


# ==================================================
# READ-ONLY DATABASE CONNECTION
# ==================================================

def open_database():

    database_uri = (
        DATABASE_PATH.resolve().as_uri()
        + "?mode=ro"
    )

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=3,
    )

    connection.row_factory = sqlite3.Row

    return connection


# ==================================================
# DASHBOARD TELEMETRY
# ==================================================

def get_dashboard_statistics():

    today = date.today()

    start_date = today - timedelta(days=6)

    timeline = {

        (start_date + timedelta(days=index))
        .isoformat(): {

            "attacks": 0,

            "normal": 0,

        }

        for index in range(7)

    }

    severity_distribution = {

        severity: 0

        for severity in SEVERITIES

    }

    with closing(open_database()) as connection:

        connection.execute("BEGIN")

        # Overall prediction statistics

        prediction_stats = connection.execute(
            """
            SELECT
                COUNT(*) AS total_predictions,
                COALESCE(
                    SUM(
                        CASE
                            WHEN prediction = 1
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS total_threats
            FROM predictions
            """
        ).fetchone()

        # Unresolved alert statistics

        alert_stats = connection.execute(
            """
            SELECT
                COUNT(*) AS open_alerts,
                COALESCE(
                    SUM(
                        CASE
                            WHEN severity = 'Critical'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS critical_alerts
            FROM alerts
            WHERE status IN (
                'New', 'Acknowledged'
            )
            """
        ).fetchone()

        # Severity distribution

        severity_rows = connection.execute(
            """
            SELECT
                severity,
                COUNT(*) AS total
            FROM alerts
            WHERE status IN (
                'New', 'Acknowledged'
            )
            GROUP BY severity
            """
        ).fetchall()

        for row in severity_rows:

            severity = row["severity"]

            if severity in severity_distribution:

                severity_distribution[severity] = (
                    row["total"]
                )

        # Last seven calendar days

        timeline_rows = connection.execute(
            """
            SELECT
                SUBSTR(created_at, 1, 10) AS day,
                SUM(
                    CASE
                        WHEN prediction = 1
                        THEN 1
                        ELSE 0
                    END
                ) AS attacks,
                SUM(
                    CASE
                        WHEN prediction = 0
                        THEN 1
                        ELSE 0
                    END
                ) AS normal
            FROM predictions
            WHERE SUBSTR(created_at, 1, 10)
                BETWEEN ? AND ?
            GROUP BY day
            ORDER BY day
            """,
            (
                start_date.isoformat(),
                today.isoformat(),
            ),
        ).fetchall()

        for row in timeline_rows:

            if row["day"] in timeline:

                timeline[row["day"]] = {

                    "attacks": row["attacks"],

                    "normal": row["normal"],

                }

        # Latest eight alerts

        recent_alerts = connection.execute(
            """
            SELECT
                id AS alert_id,
                title,
                severity,
                status,
                created_at
            FROM alerts
            ORDER BY id DESC
            LIMIT 8
            """
        ).fetchall()

    return {

        "total_predictions":
            prediction_stats["total_predictions"],

        "total_threats":
            prediction_stats["total_threats"],

        "open_alerts":
            alert_stats["open_alerts"],

        "critical_alerts":
            alert_stats["critical_alerts"],

        "severity_distribution":
            severity_distribution,

        "timeline": [

            {
                "date": day,
                **values,
            }

            for day, values in timeline.items()

        ],

        "recent_alerts": [

            dict(row)

            for row in recent_alerts

        ],

    }


# ==================================================
# GATEWAY HEALTH
# ==================================================

@app.get("/api/health")
def gateway_health():

    return {

        "status": "healthy",

        "service": "SentinelAI Backend Gateway",

        "version": "2.0.0",

    }


# ==================================================
# PROTECTED DASHBOARD ENDPOINT
# ==================================================

@app.get("/api/dashboard")
def dashboard(
    username: str = Depends(require_session),
):

    try:

        statistics = get_dashboard_statistics()

    except sqlite3.Error:

        raise HTTPException(

            status_code=503,

            detail="Security database unavailable.",

        ) from None

    return {

        **statistics,

        "services": get_service_health(),

    }
# ==================================================
# MODULE 13 DETECTION ROUTES
# ==================================================

from detection import create_detection_router

app.include_router(

    create_detection_router(

        require_session=require_session,

        base_url=API_BASE_URL,

        api_key=API_KEY,

        database_path=DATABASE_PATH,

    )

)

# ==================================================
# MODULE 13 ANALYTICS ROUTES
# ==================================================

from analytics import create_analytics_router

app.include_router(

    create_analytics_router(

        require_session=require_session,

        database_path=DATABASE_PATH,

    )

)

# ==================================================
# MODULE 13 ALERT MANAGEMENT ROUTES
# ==================================================

from alerts import create_alert_router

app.include_router(

    create_alert_router(

        require_session=require_session,

        database_path=DATABASE_PATH,

    )

)

# ==================================================
# MODULE 13 AI REPORTING ROUTES
# ==================================================

from reporting import create_reporting_router

app.include_router(

    create_reporting_router(

        require_session=require_session,

        base_url=API_BASE_URL,

        api_key=API_KEY,

    )

)

# ==================================================
# MODULE 13 SYSTEM HEALTH
# ==================================================

from system_health import create_system_health_router

app.include_router(

    create_system_health_router(

        require_session=require_session,

        get_internal_api=get_internal_api,

        database_path=DATABASE_PATH,

    )

)


# ==================================================
# GATEWAY REQUEST SIZE PROTECTION
# ==================================================

from security import RequestSizeLimitMiddleware

app.add_middleware(
    RequestSizeLimitMiddleware
)


