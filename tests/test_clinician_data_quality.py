import sqlite3

import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.main import app
import simulator.live_feed as feed


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use separate temporary databases for the application and feed."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "application_test.db",
    )
    monkeypatch.setattr(
        feed,
        "QUEUE_FILE",
        tmp_path / "queue_test.db",
    )

    database.initialize_database()
    feed.initialize_queue()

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
                    patient_id, age, diabetic, hypertension,
                    heart_disease, previous_admission,
                    clinician_id, risk_group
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
        ("QUALITY-CL003", "P001"),
        ("QUALITY-CL001", "P002"),
    ]:
        reading = {
            "event_id": event_id,
            "patient_id": patient_id,
            "timestamp": "2026-11-17T00:00:00+00:00",
            "spo2": 85,
            "systolic_bp": 109,
            "diastolic_bp": 72,
            "temperature": 37.0,
            "glucose": None,
        }

        feed.queue_reading(reading)
        feed.move_to_review(
            event_id,
            "HTTP 422: missing required field(s): heart_rate",
        )

    with TestClient(app) as test_client:
        yield test_client


def test_data_quality_requires_authentication(client):
    response = client.get("/clinician/data-quality")

    assert response.status_code == 401


def test_clinician_sees_only_assigned_patient_issue(client):
    response = client.get(
        "/clinician/data-quality",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 200
    issues = response.json()["issues"]

    assert len(issues) == 1
    assert issues[0]["event_id"] == "QUALITY-CL003"
    assert issues[0]["patient_id"] == "P001"
    assert "heart_rate" in issues[0]["reason"]


def test_other_clinician_sees_only_their_patient_issue(client):
    response = client.get(
        "/clinician/data-quality",
        auth=("CL001", "test-password-one"),
    )

    assert response.status_code == 200
    issues = response.json()["issues"]

    assert len(issues) == 1
    assert issues[0]["event_id"] == "QUALITY-CL001"
    assert issues[0]["patient_id"] == "P002"


def test_missing_review_database_reports_error(client, tmp_path, monkeypatch):
    # A missing review database must not be reported as an empty issue list.
    monkeypatch.setattr(
        feed,
        "QUEUE_FILE",
        tmp_path / "missing_queue.db",
    )

    response = client.get(
        "/clinician/data-quality",
        auth=("CL003", "test-password-three"),
    )

    assert response.status_code == 503