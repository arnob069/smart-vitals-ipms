import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.main import app
from app.reading_store import save_reading


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use a separate temporary database, not the live project database."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "acknowledgement_test.db",
    )
    database.initialize_database()

    connection = database.get_connection()

    try:
        with connection:
            connection.executemany(
                """
                INSERT INTO clinicians (clinician_id, password_hash)
                VALUES (?, ?)
                """,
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
                    ("P002", 60, 0, 0, 0, 0, "CL001", "Low"),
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


def test_acknowledgement_requires_authentication(client):
    response = client.post(
        "/clinician/alerts/EVENT-CL003/acknowledge"
    )

    assert response.status_code == 401


def test_assigned_clinician_can_acknowledge_alert(client):
    response = client.post(
        "/clinician/alerts/EVENT-CL003/acknowledge",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "acknowledged"

    alerts = client.get(
        "/clinician/alerts",
        auth=("CL003", "test-password-three"),
    ).json()["alerts"]

    assert alerts[0]["event_id"] == "EVENT-CL003"
    assert alerts[0]["status"] == "acknowledged"

    history = client.get(
        "/clinician/patients/P001/history",
        auth=("CL003", "test-password-three"),
    ).json()["readings"]

    assert history[0]["alert_status"] == "acknowledged"


def test_other_clinician_cannot_acknowledge_alert(client):
    response = client.post(
        "/clinician/alerts/EVENT-CL003/acknowledge",
        auth=("CL001", "test-password-one"),
    )

    assert response.status_code == 404

    alerts = client.get(
        "/clinician/alerts",
        auth=("CL003", "test-password-three"),
    ).json()["alerts"]

    assert alerts[0]["status"] == "open"


def test_unknown_alert_returns_not_found(client):
    response = client.post(
        "/clinician/alerts/UNKNOWN-EVENT/acknowledge",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 404


def test_acknowledging_twice_keeps_the_alert_acknowledged(client):
    path = "/clinician/alerts/EVENT-CL003/acknowledge"
    credentials = ("CL003", "test-password-three")

    first = client.post(path, auth=credentials)
    second = client.post(path, auth=credentials)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "acknowledged"