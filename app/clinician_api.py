import json
import sqlite3
from contextlib import closing

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.auth import authenticate_clinician
from app.database import get_connection
from app.reading_quality import reading_review_flags, receipt_timing
import simulator.live_feed as feed


router = APIRouter(prefix="/clinician", tags=["Clinician"])


class ThresholdUpdate(BaseModel):
    """Synthetic-data demonstration threshold."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    spo2_min: float = Field(ge=0, le=100)


def require_assigned_patient(connection, patient_id, clinician_id):
    """Return 404 when the patient does not exist or is not assigned."""
    patient = connection.execute(
        """
        SELECT patient_id
        FROM patients
        WHERE patient_id = ? AND clinician_id = ?
        """,
        (patient_id, clinician_id),
    ).fetchone()

    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")


@router.get("/patients")
def list_my_patients(
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return only patients assigned to the authenticated clinician."""
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT patient_id, age, diabetic, hypertension, heart_disease,
                   previous_admission, risk_group
            FROM patients
            WHERE clinician_id = ?
            ORDER BY patient_id
            """,
            (clinician_id,),
        ).fetchall()

        return {"patients": [dict(row) for row in rows]}
    finally:
        connection.close()


def with_receipt_timing(row):
    """Add freshness using timestamps saved when the event first arrived."""
    return {**dict(row), **receipt_timing(row["timestamp"], row["received_at"])}


@router.get("/alerts")
def list_my_alerts(
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return linked alerts for the authenticated clinician's patients."""
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT a.event_id, a.clinician_id, a.created_at, a.status,
                   r.patient_id, r.timestamp, r.received_at, r.prediction,
                   r.heart_rate, r.spo2, r.systolic_bp, r.diastolic_bp,
                   r.temperature, r.glucose,
                   d.spo2_min_at_alert,
                   CASE
                       WHEN d.event_id IS NOT NULL
                            AND r.prediction = 'Critical'
                           THEN 'Model Critical and SpO2 below threshold'
                       WHEN d.event_id IS NOT NULL
                           THEN 'SpO2 below threshold'
                       WHEN r.prediction = 'Critical'
                           THEN 'Model Critical'
                       ELSE 'Unknown'
                   END AS alert_reason
            FROM alerts AS a
            JOIN readings AS r ON r.event_id = a.event_id
            JOIN patients AS p ON p.patient_id = r.patient_id
            LEFT JOIN threshold_alert_details AS d
                ON d.event_id = a.event_id
            WHERE a.clinician_id = ?
              AND p.clinician_id = ?
            ORDER BY a.created_at DESC, a.event_id
            """,
            (clinician_id, clinician_id),
        ).fetchall()

        return {"alerts": [with_receipt_timing(row) for row in rows]}
    finally:
        connection.close()


@router.post("/alerts/{event_id}/acknowledge")
def acknowledge_alert(
    event_id: str,
    clinician_id: str = Depends(authenticate_clinician),
):
    """Mark an accessible alert as acknowledged."""
    connection = get_connection()

    try:
        with connection:
            result = connection.execute(
                """
                UPDATE alerts
                SET status = 'acknowledged'
                WHERE event_id = ?
                  AND clinician_id = ?
                  AND EXISTS (
                      SELECT 1
                      FROM readings AS r
                      JOIN patients AS p ON p.patient_id = r.patient_id
                      WHERE r.event_id = alerts.event_id
                        AND p.clinician_id = ?
                  )
                """,
                (event_id, clinician_id, clinician_id),
            )

            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Alert not found")

        return {
            "event_id": event_id,
            "status": "acknowledged",
        }
    finally:
        connection.close()


@router.get("/data-quality")
def list_data_quality_issues(
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return review items for the clinician's currently assigned patients."""
    connection = get_connection()

    try:
        rows = connection.execute(
            "SELECT patient_id FROM patients WHERE clinician_id = ?",
            (clinician_id,),
        ).fetchall()

        assigned_patients = {row["patient_id"] for row in rows}
    finally:
        connection.close()

    try:
        # Read-only mode prevents a missing database from being created
        # and incorrectly reported as an empty review list.
        queue_uri = feed.QUEUE_FILE.resolve().as_uri() + "?mode=ro"

        with closing(sqlite3.connect(queue_uri, uri=True)) as queue_connection:
            review_rows = queue_connection.execute(
                """
                SELECT event_id, payload, reason
                FROM review_readings
                ORDER BY rowid
                """
            ).fetchall()

        issues = []

        for event_id, payload_text, reason in review_rows:
            payload = json.loads(payload_text)

            if not isinstance(payload, dict):
                raise ValueError("Review payload is not an object")

            patient_id = payload.get("patient_id")

            # Items without a usable assigned patient remain available
            # to the feed operator, not in a clinician's list.
            if not isinstance(patient_id, str):
                continue

            if patient_id not in assigned_patients:
                continue

            timestamp = payload.get("timestamp")

            issues.append(
                {
                    "event_id": event_id,
                    "patient_id": patient_id,
                    "timestamp": timestamp if isinstance(timestamp, str) else None,
                    "reason": reason,
                }
            )

        return {"issues": issues}

    except (sqlite3.Error, OSError, ValueError, TypeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Data-quality review list is unavailable",
        ) from error


@router.get("/reading-quality")
def list_accepted_reading_quality(
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return review flags for accepted readings belonging to assigned patients."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT r.event_id, r.patient_id, r.timestamp, r.received_at,
                   'complete' AS reading_status,
                   json_object(
                       'heart_rate', r.heart_rate, 'spo2', r.spo2,
                       'systolic_bp', r.systolic_bp, 'diastolic_bp', r.diastolic_bp,
                       'temperature', r.temperature
                   ) AS payload_json
            FROM readings AS r
            JOIN patients AS p ON p.patient_id = r.patient_id
            WHERE p.clinician_id = ?
            UNION ALL
            SELECT i.event_id, i.patient_id, i.timestamp, i.received_at,
                   'incomplete' AS reading_status, i.payload_json
            FROM incomplete_readings AS i
            JOIN patients AS p ON p.patient_id = i.patient_id
            WHERE p.clinician_id = ?
            ORDER BY received_at DESC, event_id
            """,
            (clinician_id, clinician_id),
        )

        issues = []
        for row in rows:
            event = with_receipt_timing(row)
            values = json.loads(event.pop("payload_json"))
            flags = reading_review_flags(values, event["arrival_status"])
            issues.extend({**event, **flag} for flag in flags)

    return {"issues": issues}


@router.post("/incomplete-events/{event_id:path}/acknowledge")
def acknowledge_incomplete_alert(
    event_id: str,
    clinician_id: str = Depends(authenticate_clinician),
):
    """Mark a rule-based alert as seen by the current assignee."""
    connection = get_connection()
    try:
        with connection:
            result = connection.execute(
                """
                UPDATE incomplete_rule_alerts
                SET status = 'acknowledged'
                WHERE event_id = ?
                  AND EXISTS (
                      SELECT 1
                      FROM incomplete_readings AS i
                      JOIN patients AS p ON p.patient_id = i.patient_id
                      WHERE i.event_id = incomplete_rule_alerts.event_id
                        AND p.clinician_id = ?
                  )
                """,
                (event_id, clinician_id),
            )
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Alert not found")
        return {"event_id": event_id, "status": "acknowledged"}
    finally:
        connection.close()


@router.get("/incomplete-events")
def list_incomplete_events(
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return incomplete events for currently assigned patients."""
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT i.event_id, i.patient_id, i.timestamp, i.received_at,
                   i.missing_fields_json, i.spo2_assessment,
                   a.status AS rule_alert_status,
                   a.spo2_value,
                   a.spo2_min_at_alert
            FROM incomplete_readings AS i
            JOIN patients AS p ON p.patient_id = i.patient_id
            LEFT JOIN incomplete_rule_alerts AS a
                ON a.event_id = i.event_id
            WHERE p.clinician_id = ?
            ORDER BY i.received_at DESC, i.event_id
            """,
            (clinician_id,),
        ).fetchall()

        events = []

        for row in rows:
            missing_fields = json.loads(row["missing_fields_json"])

            if not isinstance(missing_fields, list):
                raise ValueError("Stored missing fields must be a list")

            events.append(
                {
                    "event_id": row["event_id"],
                    "patient_id": row["patient_id"],
                    "timestamp": row["timestamp"],
                    "received_at": row["received_at"],
                    "missing_fields": missing_fields,
                    "spo2_assessment": row["spo2_assessment"],
                    "rule_alert_status": row["rule_alert_status"],
                    "spo2_value": row["spo2_value"],
                    "spo2_min_at_alert": row["spo2_min_at_alert"],
                    **receipt_timing(row["timestamp"], row["received_at"]),
                }
            )

        return {"events": events}

    except (sqlite3.Error, ValueError, TypeError) as error:
        raise HTTPException(
            status_code=503,
            detail="Incomplete events are unavailable",
        ) from error
    finally:
        connection.close()


@router.get("/patients/{patient_id}/history")
def patient_history(
    patient_id: str,
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return a patient's readings and linked alerts in measurement order."""
    connection = get_connection()

    try:
        require_assigned_patient(connection, patient_id, clinician_id)

        rows = connection.execute(
            """
            SELECT r.event_id, r.timestamp, r.received_at, r.prediction,
                   r.heart_rate, r.spo2, r.systolic_bp, r.diastolic_bp,
                   r.temperature, r.glucose,
                   a.created_at AS alert_created_at,
                   a.status AS alert_status,
                   d.spo2_min_at_alert,
                   CASE
                       WHEN a.event_id IS NULL
                           THEN NULL
                       WHEN d.event_id IS NOT NULL
                            AND r.prediction = 'Critical'
                           THEN 'Model Critical and SpO2 below threshold'
                       WHEN d.event_id IS NOT NULL
                           THEN 'SpO2 below threshold'
                       WHEN r.prediction = 'Critical'
                           THEN 'Model Critical'
                       ELSE 'Unknown'
                   END AS alert_reason
            FROM readings AS r
            LEFT JOIN alerts AS a
                ON a.event_id = r.event_id
                AND a.clinician_id = ?
            LEFT JOIN threshold_alert_details AS d
                ON d.event_id = a.event_id
            WHERE r.patient_id = ?
            ORDER BY r.timestamp ASC, r.event_id ASC
            """,
            (clinician_id, patient_id),
        ).fetchall()

        return {
            "patient_id": patient_id,
            "readings": [with_receipt_timing(row) for row in rows],
        }
    finally:
        connection.close()


@router.get("/patients/{patient_id}/thresholds")
def get_patient_thresholds(
    patient_id: str,
    clinician_id: str = Depends(authenticate_clinician),
):
    """Return the patient's configured SpO2 threshold, if present."""
    connection = get_connection()

    try:
        require_assigned_patient(connection, patient_id, clinician_id)

        row = connection.execute(
            "SELECT spo2_min FROM patient_thresholds WHERE patient_id = ?",
            (patient_id,),
        ).fetchone()

        return {
            "patient_id": patient_id,
            "spo2_min": row["spo2_min"] if row is not None else None,
        }
    finally:
        connection.close()


@router.put("/patients/{patient_id}/thresholds")
def update_patient_thresholds(
    patient_id: str,
    update: ThresholdUpdate,
    clinician_id: str = Depends(authenticate_clinician),
):
    """Set the patient's SpO2 threshold for synthetic-data testing."""
    connection = get_connection()

    try:
        with connection:
            require_assigned_patient(connection, patient_id, clinician_id)

            connection.execute(
                """
                INSERT INTO patient_thresholds (patient_id, spo2_min)
                VALUES (?, ?)
                ON CONFLICT(patient_id)
                DO UPDATE SET spo2_min = excluded.spo2_min
                """,
                (patient_id, update.spo2_min),
            )

        return {
            "patient_id": patient_id,
            "spo2_min": update.spo2_min,
        }
    finally:
        connection.close()