
import sqlite3

from datetime import datetime
from contextlib import closing
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path,
)

from pydantic import BaseModel, ConfigDict


# ==================================================
# ALERT STATUS REQUEST
# ==================================================

class AlertStatusRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: Literal["Acknowledged", "Resolved"]


# ==================================================
# DATABASE CONNECTION
# ==================================================

def connect_database(database_path, writable=False):

    mode = "rw" if writable else "ro"

    connection = sqlite3.connect(
        database_path.resolve().as_uri()
        + f"?mode={mode}",
        uri=True,
        timeout=5,
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==================================================
# ALERT MANAGEMENT ROUTER
# ==================================================

def create_alert_router(
    require_session,
    database_path,
):

    router = APIRouter(
        prefix="/api/alerts",
        dependencies=[Depends(require_session)],
    )


    # ==============================================
    # ALERT HISTORY
    # ==============================================

    @router.get("")
    def alert_history(

        page: int = Query(1, ge=1, le=1000000),

        page_size: int = Query(20, ge=1, le=100),

        severity: Literal[
            "All", "Critical", "High", "Medium", "Low"
        ] = "All",

        status: Literal[
            "All", "New", "Acknowledged", "Resolved"
        ] = "All",

        search: str = Query("", max_length=255),

    ):

        conditions = []

        parameters = []

        if severity != "All":

            conditions.append("a.severity = ?")

            parameters.append(severity)

        if status != "All":

            conditions.append("a.status = ?")

            parameters.append(status)

        search = search.strip()

        if search:

            conditions.append(
                """
                (
                    CAST(a.id AS TEXT) = ?
                    OR CAST(a.prediction_id AS TEXT) = ?
                    OR INSTR(
                        LOWER(COALESCE(a.source_file, '')),
                        LOWER(?)
                    ) > 0
                )
                """
            )

            parameters.extend(
                [search, search, search]
            )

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

                summary = connection.execute(
                    """
                    SELECT
                        COUNT(*) AS total_alerts,
                        COALESCE(SUM(
                            CASE WHEN status = 'New'
                            THEN 1 ELSE 0 END
                        ), 0) AS new_alerts,
                        COALESCE(SUM(
                            CASE WHEN status = 'Acknowledged'
                            THEN 1 ELSE 0 END
                        ), 0) AS acknowledged_alerts,
                        COALESCE(SUM(
                            CASE WHEN status = 'Resolved'
                            THEN 1 ELSE 0 END
                        ), 0) AS resolved_alerts
                    FROM alerts
                    """
                ).fetchone()

                total = connection.execute(
                    "SELECT COUNT(*) FROM alerts a" + where,
                    parameters,
                ).fetchone()[0]

                rows = connection.execute(
                    """
                    SELECT
                        a.id AS alert_id,
                        a.prediction_id,
                        a.severity,
                        a.title,
                        a.description,
                        a.status,
                        a.source_file,
                        a.attack_probability,
                        a.created_at,
                        a.acknowledged_at,
                        a.resolved_at,
                        p.label,
                        p.normal_probability,
                        p.threshold,
                        p.record_index,
                        CASE
                            WHEN p.id IS NULL THEN 0
                            ELSE 1
                        END AS evidence_available
                    FROM alerts a
                    LEFT JOIN predictions p
                        ON a.prediction_id = p.id
                    """
                    + where
                    + " ORDER BY a.id DESC LIMIT ? OFFSET ?",
                    [
                        *parameters,
                        page_size,
                        offset,
                    ],
                ).fetchall()

        except sqlite3.Error:

            raise HTTPException(
                status_code=503,
                detail="Alert database unavailable.",
            ) from None

        return {

            "summary": dict(summary),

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
    # UPDATE ALERT STATUS
    # ==============================================

    @router.patch("/{alert_id}/status")
    def update_alert_status(

        payload: AlertStatusRequest,

        alert_id: int = Path(
            ...,
            ge=1,
            le=9223372036854775807,
        ),

    ):

        new_status = payload.status

        expected_status = (
            "New"
            if new_status == "Acknowledged"
            else "Acknowledged"
        )

        timestamp = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        try:

            with closing(
                connect_database(
                    database_path,
                    writable=True,
                )
            ) as connection:

                with connection:

                    connection.execute(
                        "BEGIN IMMEDIATE"
                    )

                    alert = connection.execute(
                        """
                        SELECT id, status
                        FROM alerts
                        WHERE id = ?
                        """,
                        (alert_id,),
                    ).fetchone()

                    if not alert:

                        raise HTTPException(
                            status_code=404,
                            detail="Alert not found.",
                        )

                    if alert["status"] != expected_status:

                        raise HTTPException(
                            status_code=409,
                            detail=(
                                "Invalid alert lifecycle transition. "
                                "Refresh the alert and try again."
                            ),
                        )

                    cursor = connection.execute(
                        """
                        UPDATE alerts
                        SET
                            status = ?,

                            acknowledged_at = CASE
                                WHEN ? = 'Acknowledged'
                                    THEN ?
                                ELSE acknowledged_at
                            END,

                            resolved_at = CASE
                                WHEN ? = 'Resolved'
                                    THEN ?
                                ELSE resolved_at
                            END

                        WHERE id = ?
                            AND status = ?
                        """,
                        (
                            new_status,
                            new_status,
                            timestamp,
                            new_status,
                            timestamp,
                            alert_id,
                            expected_status,
                        ),
                    )

                    if cursor.rowcount != 1:

                        raise HTTPException(
                            status_code=409,
                            detail="Alert status has changed.",
                        )

        except sqlite3.Error:

            raise HTTPException(
                status_code=503,
                detail="Unable to update alert status.",
            ) from None

        return {

            "status": "success",

            "alert_id": alert_id,

            "previous_status": expected_status,

            "current_status": new_status,

            "updated_at": timestamp,

        }

    return router
