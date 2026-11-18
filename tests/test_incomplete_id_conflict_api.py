"""API test for an event ID already used by an incomplete reading."""

from fastapi.testclient import TestClient

import app.database as database
import app.main as main
from app.incomplete_store import save_incomplete_reading


def test_complete_event_conflicting_with_incomplete_event_returns_409(
    tmp_path, monkeypatch, ingestion_headers
):
    # Use a temporary database instead of the local application database.
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "incomplete_id_conflict_api.db",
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
    finally:
        connection.close()

    incomplete = {
        "event_id": "CONFLICT-API-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": 89,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }

    save_incomplete_reading(
        payload=incomplete,
        missing_fields=["heart_rate"],
        received_at="2026-11-17T00:00:01+00:00",
    )

    complete = dict(incomplete)
    complete["heart_rate"] = 70

    # Fix the prediction so this test focuses on event-ID handling.
    monkeypatch.setattr(main, "classify_reading", lambda reading: "Normal")

    with TestClient(main.app, headers=ingestion_headers) as client:
        response = client.post("/readings", json=complete)

    assert response.status_code == 409

    connection = database.get_connection()

    try:
        incomplete_count = connection.execute(
            """
            SELECT COUNT(*) FROM incomplete_readings
            WHERE event_id = ?
            """,
            ("CONFLICT-API-001",),
        ).fetchone()[0]

        complete_count = connection.execute(
            """
            SELECT COUNT(*) FROM readings
            WHERE event_id = ?
            """,
            ("CONFLICT-API-001",),
        ).fetchone()[0]
    finally:
        connection.close()

    assert incomplete_count == 1
    assert complete_count == 0