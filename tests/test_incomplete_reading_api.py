"""API tests for selected incomplete synthetic readings."""

import json

import pytest
from fastapi.testclient import TestClient

import app.database as database
import app.main as main


@pytest.fixture
def client(tmp_path, monkeypatch, ingestion_headers):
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

    with TestClient(main.app, headers=ingestion_headers) as test_client:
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


@pytest.mark.parametrize(
    ("first_has_null", "retry_has_null"),
    [
        (False, True),
        (True, False),
    ],
)
def test_missing_and_null_vital_are_equivalent_on_retry(
    client, first_has_null, retry_has_null
):
    """Accept equivalent retries while rejecting a changed measurement."""
    set_threshold(90)

    original = incomplete_reading(85)

    if first_has_null:
        original["heart_rate"] = None

    retry = incomplete_reading(85)

    if retry_has_null:
        retry["heart_rate"] = None

    first_response = client.post("/readings", json=original)
    retry_response = client.post("/readings", json=retry)

    assert first_response.status_code == 201
    assert retry_response.status_code == 200
    assert retry_response.json()["stored"] is True
    assert retry_response.json()["already_stored"] is True

    # Changing an actual measurement must still produce a conflict.
    changed_retry = dict(retry)
    changed_retry["spo2"] = 86

    conflict_response = client.post("/readings", json=changed_retry)
    assert conflict_response.status_code == 409

    connection = database.get_connection()

    try:
        event_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_readings"
        ).fetchone()[0]

        alert_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_rule_alerts"
        ).fetchone()[0]

        stored_row = connection.execute(
            """
            SELECT payload_json
            FROM incomplete_readings
            WHERE event_id = ?
            """,
            ("INCOMPLETE-TEST-001",),
        ).fetchone()
    finally:
        connection.close()

    assert event_count == 1
    assert alert_count == 1

    # The first validated payload remains stored as submitted.
    stored_payload = json.loads(stored_row["payload_json"])

    if first_has_null:
        assert "heart_rate" in stored_payload
        assert stored_payload["heart_rate"] is None
    else:
        assert "heart_rate" not in stored_payload