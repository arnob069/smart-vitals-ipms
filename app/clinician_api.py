from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.auth import authenticate_clinician
from app.database import get_connection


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
                   r.patient_id, r.timestamp, r.prediction,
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

        return {"alerts": [dict(row) for row in rows]}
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
            "readings": [dict(row) for row in rows],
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