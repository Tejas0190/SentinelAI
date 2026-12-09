
import sqlite3

from datetime import date, timedelta
from contextlib import closing
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)


# ==================================================
# DATABASE CONNECTION
# ==================================================

def connect_database(database_path):

    connection = sqlite3.connect(
        database_path.resolve().as_uri() + "?mode=ro",
        uri=True,
        timeout=5,
    )

    connection.row_factory = sqlite3.Row

    return connection


# ==================================================
# ANALYTICS ROUTER
# ==================================================

def create_analytics_router(
    require_session,
    database_path,
):

    router = APIRouter(
        prefix="/api/analytics",
        dependencies=[Depends(require_session)],
    )


    # ==============================================
    # PREDICTION HISTORY
    # ==============================================

    @router.get("/history")
    def prediction_history(

        page: int = Query(1, ge=1, le=1000000),

        page_size: int = Query(20, ge=1, le=100),

        classification: Literal[
            "All", "Attack", "Normal"
        ] = "All",

        search: str = Query("", max_length=255),

    ):

        conditions = []
        parameters = []

        if classification != "All":

            conditions.append("label = ?")
            parameters.append(classification)

        search = search.strip()

        if search:

            conditions.append(
                """
                (
                    CAST(id AS TEXT) = ?
                    OR INSTR(
                        LOWER(COALESCE(source_file, '')),
                        LOWER(?)
                    ) > 0
                )
                """
            )

            parameters.extend([search, search])

        where = (
            " WHERE " + " AND ".join(conditions)
            if conditions else ""
        )

        offset = (page - 1) * page_size

        try:

            with closing(
                connect_database(database_path)
            ) as connection:

                connection.execute("BEGIN")

                total = connection.execute(
                    "SELECT COUNT(*) FROM predictions"
                    + where,
                    parameters,
                ).fetchone()[0]

                rows = connection.execute(
                    """
                    SELECT
                        id AS prediction_id,
                        record_index,
                        prediction,
                        label,
                        attack_probability,
                        normal_probability,
                        threshold,
                        status,
                        source_file,
                        created_at
                    FROM predictions
                    """
                    + where
                    + " ORDER BY id DESC LIMIT ? OFFSET ?",
                    [
                        *parameters,
                        page_size,
                        offset,
                    ],
                ).fetchall()

        except sqlite3.Error:

            raise HTTPException(
                status_code=503,
                detail="Prediction history unavailable.",
            ) from None

        return {
            "total_records": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (
                total + page_size - 1
            ) // page_size,
            "results": [
                dict(row) for row in rows
            ],
        }


    # ==============================================
    # THREAT INTELLIGENCE
    # ==============================================

    @router.get("/intelligence")
    def threat_intelligence():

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

        probability_ranges = {

            "0–<20%": 0,
            "20–<40%": 0,
            "40–<60%": 0,
            "60–<80%": 0,
            "80–100%": 0,

        }

        severity_distribution = {

            "Critical": 0,
            "High": 0,
            "Medium": 0,
            "Low": 0,

        }

        try:

            with closing(
                connect_database(database_path)
            ) as connection:

                connection.execute("BEGIN")

                summary = connection.execute(
                    """
                    SELECT
                        COUNT(*) AS total_predictions,
                        COALESCE(SUM(
                            CASE WHEN prediction = 1
                            THEN 1 ELSE 0 END
                        ), 0) AS attacks,
                        COALESCE(SUM(
                            CASE WHEN prediction = 0
                            THEN 1 ELSE 0 END
                        ), 0) AS normal
                    FROM predictions
                    """
                ).fetchone()

                timeline_rows = connection.execute(
                    """
                    SELECT
                        SUBSTR(created_at, 1, 10) AS day,
                        SUM(
                            CASE WHEN prediction = 1
                            THEN 1 ELSE 0 END
                        ) AS attacks,
                        SUM(
                            CASE WHEN prediction = 0
                            THEN 1 ELSE 0 END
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

                probability_rows = connection.execute(
                    """
                    SELECT
                        CASE
                            WHEN attack_probability < 0.2
                                THEN '0–<20%'
                            WHEN attack_probability < 0.4
                                THEN '20–<40%'
                            WHEN attack_probability < 0.6
                                THEN '40–<60%'
                            WHEN attack_probability < 0.8
                                THEN '60–<80%'
                            ELSE '80–100%'
                        END AS probability_range,
                        COUNT(*) AS total
                    FROM predictions
                    WHERE attack_probability BETWEEN 0 AND 1
                    GROUP BY probability_range
                    """
                ).fetchall()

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

            for row in timeline_rows:

                timeline[row["day"]] = {
                    "attacks": row["attacks"],
                    "normal": row["normal"],
                }

            for row in probability_rows:

                probability_ranges[
                    row["probability_range"]
                ] = row["total"]

            for row in severity_rows:

                if row["severity"] in severity_distribution:

                    severity_distribution[
                        row["severity"]
                    ] = row["total"]

        except sqlite3.Error:

            raise HTTPException(
                status_code=503,
                detail="Security analytics unavailable.",
            ) from None

        total = summary["total_predictions"]

        attack_rate = (
            summary["attacks"] / total * 100
            if total else 0
        )

        return {

            "total_predictions": total,

            "attacks": summary["attacks"],

            "normal": summary["normal"],

            "attack_rate": round(attack_rate, 2),

            "timeline": [
                {
                    "date": day,
                    **values,
                }
                for day, values in timeline.items()
            ],

            "probability_distribution": [
                {
                    "range": name,
                    "count": count,
                }
                for name, count
                in probability_ranges.items()
            ],

            "severity_distribution":
                severity_distribution,

        }

    return router
