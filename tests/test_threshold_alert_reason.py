import app.database as database
import app.reading_store as reading_store


def test_threshold_alert_records_trigger_value(tmp_path, monkeypatch):
    """Keep the threshold used for an alert even if settings later change."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "threshold_reason_test.db",
    )
    database.initialize_database()

    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                INSERT INTO patients (
                    patient_id, age, diabetic, hypertension, heart_disease,
                    previous_admission, clinician_id, risk_group
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("P001", 50, 0, 0, 0, 0, "CL003", "Low"),
            )
            connection.execute(
                """
                INSERT INTO patient_thresholds (patient_id, spo2_min)
                VALUES (?, ?)
                """,
                ("P001", 90),
            )
    finally:
        connection.close()

    reading = {
        "event_id": "REASON-001",
        "patient_id": "P001",
        "timestamp": "2026-11-13T10:00:00+00:00",
        "received_at": "2026-11-13T10:00:01+00:00",
        "diabetic": 0,
        "risk_group": "Low",
        "heart_rate": 70,
        "spo2": 89,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
        "prediction": "Normal",
    }

    reading_store.save_reading(reading)

    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                UPDATE patient_thresholds
                SET spo2_min = ?
                WHERE patient_id = ?
                """,
                (85, "P001"),
            )

        detail = connection.execute(
            """
            SELECT spo2_min_at_alert
            FROM threshold_alert_details
            WHERE event_id = ?
            """,
            ("REASON-001",),
        ).fetchone()
    finally:
        connection.close()

    assert detail is not None
    assert detail["spo2_min_at_alert"] == 90