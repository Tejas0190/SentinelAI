
import sqlite3
import json
import math

from pathlib import Path
from datetime import datetime, timezone


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = (
    PROJECT_ROOT
    / "Module-11"
    / "dashboard"
    / "data"
    / "sentinelai.db"
)


# --------------------------------------------------
# READ-ONLY DATABASE CONNECTION
# --------------------------------------------------

def get_database_connection():

    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(
            "SentinelAI database not found."
        )

    connection = sqlite3.connect(
        DATABASE_PATH.as_uri() + "?mode=ro",
        uri=True,
        timeout=5
    )

    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# RETRIEVE AVAILABLE ALERTS
# --------------------------------------------------

def get_available_alerts():

    connection = get_database_connection()

    try:

        cursor = connection.execute("""
            SELECT
                a.id,
                a.prediction_id,
                a.title,
                a.severity,
                a.status,
                a.attack_probability,
                a.created_at
            FROM alerts AS a
            INNER JOIN predictions AS p
                ON a.prediction_id = p.id
            ORDER BY a.id DESC
        """)

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


# --------------------------------------------------
# VALIDATE DETECTION VALUES
# --------------------------------------------------

def validate_probability(value, field_name):

    if not isinstance(value, (int, float)):
        raise ValueError(
            f"Invalid numeric value: {field_name}"
        )

    if not math.isfinite(value):
        raise ValueError(
            f"Non-finite value: {field_name}"
        )

    if not 0 <= value <= 1:
        raise ValueError(
            f"Value outside allowed range: {field_name}"
        )

    return float(value)


# --------------------------------------------------
# EXTRACT INCIDENT EVIDENCE
# --------------------------------------------------

def extract_incident_evidence(alert_id):

    if (
        type(alert_id) is not int
        or alert_id <= 0
    ):
        raise ValueError("Invalid alert ID.")

    connection = get_database_connection()

    try:

        cursor = connection.execute("""
            SELECT
                a.id AS alert_id,
                a.prediction_id,
                a.title AS alert_title,
                a.description AS alert_description,
                a.severity,
                a.status AS alert_status,
                a.attack_probability
                    AS alert_attack_probability,
                a.created_at AS alert_created_at,
                a.acknowledged_at,
                a.resolved_at,

                p.record_index,
                p.prediction,
                p.label AS classification,
                p.attack_probability,
                p.normal_probability,
                p.threshold,
                p.status AS prediction_status,
                p.source_file,
                p.created_at AS prediction_created_at

            FROM alerts AS a

            INNER JOIN predictions AS p
                ON a.prediction_id = p.id

            WHERE a.id = ?
        """, (alert_id,))

        row = cursor.fetchone()

        if row is None:
            raise ValueError(
                "Alert or associated prediction not found."
            )

        attack_probability = validate_probability(
            row["attack_probability"],
            "attack_probability"
        )

        normal_probability = validate_probability(
            row["normal_probability"],
            "normal_probability"
        )

        threshold = validate_probability(
            row["threshold"],
            "threshold"
        )

        alert_probability = validate_probability(
            row["alert_attack_probability"],
            "alert_attack_probability"
        )

        if not math.isclose(
            attack_probability + normal_probability,
            1.0,
            abs_tol=0.0001
        ):
            raise ValueError(
                "Inconsistent prediction probabilities."
            )

        if not math.isclose(
            attack_probability,
            alert_probability,
            abs_tol=0.0001
        ):
            raise ValueError(
                "Alert and prediction probabilities differ."
            )

        if row["prediction"] != 1:
            raise ValueError(
                "Associated record is not an attack prediction."
            )

        if attack_probability < threshold:
            raise ValueError(
                "Attack prediction is below the decision threshold."
            )

        if row["severity"] not in {
            "Critical", "High", "Medium", "Low"
        }:
            raise ValueError("Invalid alert severity.")

        evidence = {

            "evidence_version": "1.0",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "evidence_source": "SentinelAI SQLite Database",

            "incident": {

                "alert_id": row["alert_id"],

                "prediction_id": row["prediction_id"],

                "title": row["alert_title"],

                "description": row["alert_description"],

                "severity": row["severity"],

                "status": row["alert_status"],

                "created_at": row["alert_created_at"],

                "acknowledged_at": row["acknowledged_at"],

                "resolved_at": row["resolved_at"]
            },

            "detection": {

                "model": "Random Forest Classifier",

                "record_index": row["record_index"],

                "prediction": row["prediction"],

                "classification": row["classification"],

                "attack_probability": attack_probability,

                "normal_probability": normal_probability,

                "attack_probability_percent": round(
                    attack_probability * 100,
                    2
                ),

                "normal_probability_percent": round(
                    normal_probability * 100,
                    2
                ),

                "decision_threshold": threshold,

                "prediction_status": row["prediction_status"],

                "source_file": row["source_file"],

                "created_at": row["prediction_created_at"]
            },

            "unknown_information": {

                "attack_type": None,

                "source_ip": None,

                "destination_ip": None,

                "affected_systems": None,

                "root_cause": None,

                "confirmed_business_impact": None,

                "confirmed_security_breach": None
            },

            "analyst_review_required": True
        }

        return evidence

    finally:
        connection.close()


# --------------------------------------------------
# STANDALONE EVIDENCE EXTRACTION TEST
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("SENTINELAI INCIDENT EVIDENCE EXTRACTION")
    print("=" * 60)

    alerts = get_available_alerts()

    print("\nAVAILABLE ALERTS:", len(alerts))

    for alert in alerts[:5]:

        print(
            f"Alert ID: {alert['id']} | "
            f"Severity: {alert['severity']} | "
            f"Status: {alert['status']}"
        )

    if not alerts:

        print("No alerts available for reporting.")

    else:

        selected_alert_id = alerts[0]["id"]

        print(
            "\nSELECTED ALERT ID:",
            selected_alert_id
        )

        evidence = extract_incident_evidence(
            selected_alert_id
        )

        print("\nEXTRACTED INCIDENT EVIDENCE:\n")

        print(
            json.dumps(
                evidence,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )
        )

        print("\nEvidence extraction completed successfully.")
