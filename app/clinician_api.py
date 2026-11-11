from fastapi import APIRouter, Depends, HTTPException

from app.auth import authenticate_clinician
from app.database import get_connection


router = APIRouter(prefix="/clinician", tags=["Clinician"])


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
                   r.temperature, r.glucose
            FROM alerts AS a
            JOIN readings AS r ON r.event_id = a.event_id
            JOIN patients AS p ON p.patient_id = r.patient_id
            WHERE a.clinician_id = ?
              AND p.clinician_id = ?
            ORDER BY a.created_at DESC, a.event_id
            """,
            (clinician_id, clinician_id),
        ).fetchall()

        return {"alerts": [dict(row) for row in rows]}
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

        rows = connection.execute(
            """
            SELECT r.event_id, r.timestamp, r.received_at, r.prediction,
                   r.heart_rate, r.spo2, r.systolic_bp, r.diastolic_bp,
                   r.temperature, r.glucose,
                   a.created_at AS alert_created_at,
                   a.status AS alert_status
            FROM readings AS r
            LEFT JOIN alerts AS a
                ON a.event_id = r.event_id
                AND a.clinician_id = ?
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