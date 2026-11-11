import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.main import app
from app.reading_store import save_reading


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "patient_history_test.db",
    )
    database.initialize_database()

    connection = database.get_connection()
    try:
        with connection:
            connection.executemany(
                "INSERT INTO clinicians (clinician_id, password_hash) VALUES (?, ?)",
                [
                    ("CL001", hash_password("test-password-one")),
                    ("CL003", hash_password("test-password-three")),
                ],
            )
            connection.executemany(
                """
                INSERT INTO patients (
                    patient_id, age, diabetic, hypertension, heart_disease,
                    previous_admission, clinician_id, risk_group
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    ("P001", 50, 0, 0, 0, 0, "CL003", "Low"),
                    ("P002", 60, 0, 0, 0, 0, "CL001", "Medium"),
                ],
            )
    finally:
        connection.close()

    def reading(event_id, timestamp, prediction):
        return {
            "event_id": event_id,
            "patient_id": "P001",
            "timestamp": timestamp,
            "received_at": "2026-11-10T10:05:00+00:00",
            "diabetic": 0,
            "risk_group": "Low",
            "heart_rate": 69,
            "spo2": 87,
            "systolic_bp": 115,
            "diastolic_bp": 66,
            "temperature": 36.3,
            "glucose": None,
            "prediction": prediction,
        }

    # Save in reverse order to check that the endpoint sorts by measurement time.
    save_reading(reading("LATER", "2026-11-10T10:02:00+00:00", "Critical"))
    save_reading(reading("EARLIER", "2026-11-10T10:01:00+00:00", "Normal"))

    with TestClient(app) as test_client:
        yield test_client


def test_history_requires_authentication(client):
    response = client.get("/clinician/patients/P001/history")

    assert response.status_code == 401


def test_assigned_clinician_gets_ordered_history(client):
    response = client.get(
        "/clinician/patients/P001/history",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["patient_id"] == "P001"
    assert [row["event_id"] for row in body["readings"]] == [
        "EARLIER",
        "LATER",
    ]
    assert body["readings"][0]["alert_status"] is None
    assert body["readings"][1]["alert_status"] == "open"
    assert body["readings"][1]["spo2"] == 87


def test_other_clinician_cannot_get_patient_history(client):
    response = client.get(
        "/clinician/patients/P001/history",
        auth=("CL001", "test-password-one"),
    )

    assert response.status_code == 404


def test_unknown_patient_returns_404(client):
    response = client.get(
        "/clinician/patients/UNKNOWN/history",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 404