from app.database import get_connection


def get_patient(patient_id):
    """Return a stored patient profile, or None if it is unknown."""
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT * FROM patients WHERE patient_id = ?",
            (patient_id,),
        ).fetchone()

        return dict(row) if row is not None else None
    finally:
        connection.close()


def save_reading(reading):
    """Save a reading and, if Critical, its alert in one transaction."""
    connection = get_connection()

    try:
        with connection:
            connection.execute(
                """
                INSERT INTO readings (
                    event_id,
                    patient_id,
                    timestamp,
                    received_at,
                    diabetic,
                    risk_group,
                    heart_rate,
                    spo2,
                    systolic_bp,
                    diastolic_bp,
                    temperature,
                    glucose,
                    prediction
                )
                VALUES (
                    :event_id,
                    :patient_id,
                    :timestamp,
                    :received_at,
                    :diabetic,
                    :risk_group,
                    :heart_rate,
                    :spo2,
                    :systolic_bp,
                    :diastolic_bp,
                    :temperature,
                    :glucose,
                    :prediction
                )
                """,
                reading,
            )

            if reading["prediction"] == "Critical":
                patient = connection.execute(
                    "SELECT clinician_id FROM patients WHERE patient_id = ?",
                    (reading["patient_id"],),
                ).fetchone()

                if patient is None:
                    raise ValueError("Patient not found while creating alert")

                connection.execute(
                    """
                    INSERT INTO alerts (event_id, clinician_id, created_at, status)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        reading["event_id"],
                        patient["clinician_id"],
                        reading["received_at"],
                        "open",
                    ),
                )
    finally:
        connection.close()