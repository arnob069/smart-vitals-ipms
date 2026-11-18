"""Planned API behaviour for selected incomplete synthetic readings.

These tests use a temporary database. The intended behaviour has not yet
been implemented, so the tests are expected to fail initially.
"""

import pytest
from fastapi.testclient import TestClient

import app.database as database
import app.main as main


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated database with one synthetic patient."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "incomplete_reading_test.db",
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

    def model_must_not_run(reading):
        raise AssertionError(
            "An incomplete reading must not receive a model prediction"
        )

    monkeypatch.setattr(main, "classify_reading", model_must_not_run)

    with TestClient(main.app) as test_client:
        yield test_client


def set_threshold(value):
    """Set a synthetic demonstration threshold for P001."""
    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                INSERT INTO patient_thresholds (patient_id, spo2_min)
                VALUES (?, ?)
                """,
                ("P001", value),
            )
    finally:
        connection.close()


def incomplete_reading(spo2):
    """Return a synthetic event with the heart-rate field missing."""
    return {
        "event_id": "INCOMPLETE-TEST-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": spo2,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }


@pytest.mark.parametrize(
    ("spo2", "threshold", "expected_assessment", "expected_alert"),
    [
        (89, 90, "below_threshold", True),
        (90, 90, "at_or_above_threshold", False),
        (85, None, "no_threshold", False),
    ],
)
def test_incomplete_reading_has_separate_rule_assessment(
    client, spo2, threshold, expected_assessment, expected_alert
):
    if threshold is not None:
        set_threshold(threshold)

    response = client.post("/readings", json=incomplete_reading(spo2))

    # Proposed response for a newly stored incomplete event.
    assert response.status_code == 201

    body = response.json()

    assert body["event_id"] == "INCOMPLETE-TEST-001"
    assert body["patient_id"] == "P001"
    assert body["reading_status"] == "incomplete"
    assert "heart_rate" in body["missing_fields"]
    assert body["spo2_assessment"] == expected_assessment
    assert body["rule_alert_created"] is expected_alert

    # A rule-based assessment must not be presented as a model prediction.
    assert "prediction" not in body