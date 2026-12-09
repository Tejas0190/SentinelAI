
import sqlite3
from pathlib import Path
from datetime import datetime


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATABASE_DIR = PROJECT_ROOT / "Module-11" / "dashboard" / "data"
DATABASE_PATH = DATABASE_DIR / "sentinelai.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    connection.row_factory = sqlite3.Row

    return connection



# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_prediction_store():

    with get_connection() as connection:

        # ------------------------------------------
        # PREDICTIONS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS predictions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                record_index INTEGER,

                prediction INTEGER NOT NULL,

                label TEXT NOT NULL,

                attack_probability REAL NOT NULL,

                normal_probability REAL NOT NULL,

                threshold REAL NOT NULL,

                status TEXT NOT NULL,

                source_file TEXT DEFAULT 'Single Analysis',

                created_at TEXT NOT NULL

            )
        """)

        # ------------------------------------------
        # ALERTS TABLE
        # ------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS alerts (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                prediction_id INTEGER NOT NULL,

                severity TEXT NOT NULL,

                title TEXT NOT NULL,

                description TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'New',

                source_file TEXT,

                attack_probability REAL NOT NULL,

                created_at TEXT NOT NULL,

                acknowledged_at TEXT,

                resolved_at TEXT,

                FOREIGN KEY (prediction_id)
                    REFERENCES predictions(id)

            )
        """)


# --------------------------------------------------
# ADD PREDICTIONS AND GENERATE ALERTS
# --------------------------------------------------

def add_predictions(results, source_file="Single Analysis"):

    if not results:
        return

    initialize_prediction_store()

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    inserted_predictions = []

    with get_connection() as connection:

        for result in results:

            cursor = connection.execute("""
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
            """, (
                result.get("record_index"),
                int(result["prediction"]),
                result["label"],
                float(result["attack_probability"]),
                float(result["normal_probability"]),
                float(result["threshold"]),
                result["status"],
                source_file,
                timestamp
            ))

            prediction_id = cursor.lastrowid

            inserted_predictions.append((
                prediction_id,
                result
            ))

    # Generate alerts after prediction records are committed.
    for prediction_id, result in inserted_predictions:

        create_alert_for_prediction(
            prediction_id=prediction_id,
            result=result,
            source_file=source_file
        )


# --------------------------------------------------
# GET PREDICTION HISTORY
# --------------------------------------------------

def get_prediction_history():

    initialize_prediction_store()

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM predictions
            ORDER BY id DESC
        """).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# CLEAR PREDICTION HISTORY
# --------------------------------------------------

def clear_prediction_history():

    initialize_prediction_store()

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM predictions
        """)

# --------------------------------------------------
# ALERT MANAGEMENT
# --------------------------------------------------

def create_alert_for_prediction(
    prediction_id,
    result,
    source_file="Single Analysis"
):

    # Only generate alerts for attack predictions.
    if int(result["prediction"]) != 1:
        return None

    initialize_prediction_store()

    attack_probability = float(
        result["attack_probability"]
    )

    # Determine alert severity.
    if attack_probability >= 0.95:
        severity = "Critical"

    elif attack_probability >= 0.85:
        severity = "High"

    elif attack_probability >= 0.70:
        severity = "Medium"

    else:
        severity = "Low"

    title = "Potential Malicious Activity Detected"

    description = (
        f"SentinelAI detected a potential attack. "
        f"Attack probability: {attack_probability * 100:.2f}%. "
        f"Source: {source_file}."
    )

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with get_connection() as connection:

        # Prevent duplicate alerts for the same prediction.
        existing_alert = connection.execute("""
            SELECT id
            FROM alerts
            WHERE prediction_id = ?
        """, (prediction_id,)).fetchone()

        if existing_alert:
            return existing_alert["id"]

        cursor = connection.execute("""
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
        """, (
            prediction_id,
            severity,
            title,
            description,
            source_file,
            attack_probability,
            timestamp
        ))

        return cursor.lastrowid


# --------------------------------------------------
# GET ALERT HISTORY
# --------------------------------------------------

def get_alert_history():

    initialize_prediction_store()

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                alerts.*,
                predictions.label,
                predictions.normal_probability,
                predictions.threshold,
                predictions.record_index

            FROM alerts

            LEFT JOIN predictions
                ON alerts.prediction_id = predictions.id

            ORDER BY alerts.id DESC
        """).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# UPDATE ALERT STATUS
# --------------------------------------------------

def update_alert_status(alert_id, new_status):

    allowed_statuses = [
        "New",
        "Acknowledged",
        "Resolved"
    ]

    if new_status not in allowed_statuses:
        raise ValueError("Invalid alert status.")

    initialize_prediction_store()

    timestamp = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE alerts

            SET
                status = ?,

                acknowledged_at = CASE
                    WHEN ? = 'Acknowledged' THEN ?
                    ELSE acknowledged_at
                END,

                resolved_at = CASE
                    WHEN ? = 'Resolved' THEN ?
                    ELSE resolved_at
                END

            WHERE id = ?
        """, (
            new_status,
            new_status,
            timestamp,
            new_status,
            timestamp,
            alert_id
        ))

        return cursor.rowcount > 0
