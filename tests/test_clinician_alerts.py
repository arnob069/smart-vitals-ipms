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
        tmp_path / "clinician_alerts_test.db",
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

    for event_id, patient_id in [
        ("EVENT-CL003", "P001"),
        ("EVENT-CL001", "P002"),
    ]:
        save_reading(
            {
                "event_id": event_id,
                "patient_id": patient_id,
                "timestamp": "2026-11-10T10:00:00+00:00",
                "received_at": "2026-11-10T10:00:01+00:00",
                "diabetic": 0,
                "risk_group": "Low",
                "heart_rate": 69,
                "spo2": 87,
                "systolic_bp": 115,
                "diastolic_bp": 66,
                "temperature": 36.3,
                "glucose": None,
                "prediction": "Critical",
            }
        )

    with TestClient(app) as test_client:
        yield test_client


def test_alerts_require_authentication(client):
    response = client.get("/clinician/alerts")

    assert response.status_code == 401


def test_alerts_reject_wrong_password(client):
    response = client.get(
        "/clinician/alerts",
        auth=("CL003", "wrong-password"),
    )

    assert response.status_code == 401


def test_clinician_sees_only_their_alert(client):
    response = client.get(
        "/clinician/alerts",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 200
    alerts = response.json()["alerts"]

    assert len(alerts) == 1
    assert alerts[0]["event_id"] == "EVENT-CL003"
    assert alerts[0]["patient_id"] == "P001"
    assert alerts[0]["clinician_id"] == "CL003"
    assert alerts[0]["spo2"] == 87
    assert alerts[0]["timestamp"] == "2026-11-10T10:00:00+00:00"


def test_other_clinician_sees_their_own_alert(client):
    response = client.get(
        "/clinician/alerts",
        auth=("CL001", "test-password-one"),
    )

    assert response.status_code == 200
    alerts = response.json()["alerts"]

    assert len(alerts) == 1
    assert alerts[0]["event_id"] == "EVENT-CL001"
    assert alerts[0]["patient_id"] == "P002"