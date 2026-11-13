import pytest
from fastapi.testclient import TestClient

import app.database as database
import app.reading_store as reading_store
from app.auth import authenticate_clinician
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use an isolated database and a test-only clinician identity."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "alert_reasons_api_test.db",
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

    app.dependency_overrides[authenticate_clinician] = lambda: "CL003"

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(authenticate_clinician, None)


def make_reading(event_id, spo2, prediction):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": "2026-11-13T10:00:00+00:00",
        "received_at": "2026-11-13T10:00:01+00:00",
        "diabetic": 0,
        "risk_group": "Low",
        "heart_rate": 70,
        "spo2": spo2,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
        "prediction": prediction,
    }


@pytest.mark.parametrize(
    ("spo2", "prediction", "expected_reason", "expected_threshold"),
    [
        (89, "Normal", "SpO2 below threshold", 90),
        (95, "Critical", "Model Critical", None),
        (89, "Critical", "Model Critical and SpO2 below threshold", 90),
    ],
)
def test_alert_reason_is_shown_in_alerts_and_history(
    client, spo2, prediction, expected_reason, expected_threshold
):
    reading_store.save_reading(make_reading("REASON-TEST", spo2, prediction))

    alerts_response = client.get("/clinician/alerts")
    history_response = client.get("/clinician/patients/P001/history")

    assert alerts_response.status_code == 200
    assert history_response.status_code == 200

    alerts = alerts_response.json()["alerts"]
    readings = history_response.json()["readings"]

    assert len(alerts) == 1
    assert len(readings) == 1

    assert alerts[0]["alert_reason"] == expected_reason
    assert alerts[0]["spo2_min_at_alert"] == expected_threshold
    assert readings[0]["alert_reason"] == expected_reason
    assert readings[0]["spo2_min_at_alert"] == expected_threshold


def test_reading_without_alert_has_no_reason(client):
    reading_store.save_reading(make_reading("NO-ALERT", 95, "Normal"))

    response = client.get("/clinician/patients/P001/history")

    assert response.status_code == 200
    reading = response.json()["readings"][0]
    assert reading["alert_reason"] is None
    assert reading["spo2_min_at_alert"] is None