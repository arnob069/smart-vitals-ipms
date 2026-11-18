"""Access checks for stored incomplete synthetic events."""

import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.incomplete_store import save_incomplete_reading
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated database with two synthetic clinicians."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "clinician_incomplete_events.db",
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
                    ("CL003", hash_password("temporary-test-password-3")),
                    ("CL001", hash_password("temporary-test-password-1")),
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

            connection.execute(
                """
                INSERT INTO patient_thresholds (patient_id, spo2_min)
                VALUES (?, ?)
                """,
                ("P001", 90),
            )
    finally:
        connection.close()

    payload = {
        "event_id": "INCOMPLETE-ACCESS-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": 89,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }

    save_incomplete_reading(
        payload=payload,
        missing_fields=["heart_rate"],
        received_at="2026-11-17T00:00:01+00:00",
    )

    with TestClient(app) as test_client:
        yield test_client


def test_incomplete_events_require_authentication(client):
    response = client.get("/clinician/incomplete-events")

    assert response.status_code == 401


def test_assigned_clinician_can_see_incomplete_event_and_rule_alert(client):
    response = client.get(
        "/clinician/incomplete-events",
        auth=("CL003", "temporary-test-password-3"),
    )

    assert response.status_code == 200

    events = response.json()["events"]

    assert len(events) == 1

    event = events[0]

    assert event["event_id"] == "INCOMPLETE-ACCESS-001"
    assert event["patient_id"] == "P001"
    assert "heart_rate" in event["missing_fields"]
    assert event["spo2_assessment"] == "below_threshold"
    assert event["rule_alert_status"] == "open"
    assert event["spo2_value"] == 89
    assert event["spo2_min_at_alert"] == 90

    # The rule check must not be labelled as a model prediction.
    assert "prediction" not in event


def test_other_clinician_cannot_see_unassigned_event(client):
    response = client.get(
        "/clinician/incomplete-events",
        auth=("CL001", "temporary-test-password-1"),
    )

    assert response.status_code == 200
    assert response.json()["events"] == []


def test_reassignment_shows_existing_rule_alert_to_new_clinician(client):
    """The current assignee should see the event and its stored alert."""
    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                UPDATE patients
                SET clinician_id = ?
                WHERE patient_id = ?
                """,
                ("CL001", "P001"),
            )
    finally:
        connection.close()

    new_clinician = client.get(
        "/clinician/incomplete-events",
        auth=("CL001", "temporary-test-password-1"),
    )

    previous_clinician = client.get(
        "/clinician/incomplete-events",
        auth=("CL003", "temporary-test-password-3"),
    )

    assert new_clinician.status_code == 200
    events = new_clinician.json()["events"]

    assert len(events) == 1
    assert events[0]["event_id"] == "INCOMPLETE-ACCESS-001"
    assert events[0]["rule_alert_status"] == "open"
    assert events[0]["spo2_value"] == 89
    assert events[0]["spo2_min_at_alert"] == 90

    assert previous_clinician.status_code == 200
    assert previous_clinician.json()["events"] == []
def test_only_current_assignee_can_acknowledge_rule_alert(client):
    path = "/clinician/incomplete-events/INCOMPLETE-ACCESS-001/acknowledge"
    assigned = ("CL003", "temporary-test-password-3")
    other = ("CL001", "temporary-test-password-1")

    assert client.post(path).status_code == 401
    assert client.post(path, auth=other).status_code == 404
    assert client.post(path, auth=assigned).json()["status"] == "acknowledged"
    assert client.post(path, auth=assigned).status_code == 200

    events = client.get("/clinician/incomplete-events", auth=assigned).json()["events"]
    assert events[0]["rule_alert_status"] == "acknowledged"
