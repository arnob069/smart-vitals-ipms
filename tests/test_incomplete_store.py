"""Tests for standalone incomplete-reading storage."""

import json
import sqlite3

import pytest

import app.database as database
from app.incomplete_store import EventConflictError, save_incomplete_reading


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    """Create an isolated database and one synthetic patient."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "incomplete_store_test.db",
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


@pytest.fixture
def payload():
    return {
        "event_id": "INCOMPLETE-STORE-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": 89,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }


def save(payload):
    return save_incomplete_reading(
        payload=payload,
        missing_fields=["heart_rate"],
        received_at="2026-11-17T00:00:01+00:00",
    )


def test_incomplete_event_and_rule_alert_are_stored(
    temporary_database, payload
):
    result = save(payload)

    assert result == {
        "already_stored": False,
        "spo2_assessment": "below_threshold",
        "rule_alert_created": True,
    }

    connection = database.get_connection()

    try:
        event = connection.execute(
            """
            SELECT payload_json, missing_fields_json, spo2_assessment
            FROM incomplete_readings
            WHERE event_id = ?
            """,
            (payload["event_id"],),
        ).fetchone()

        alert = connection.execute(
            """
            SELECT clinician_id, spo2_value, spo2_min_at_alert, status
            FROM incomplete_rule_alerts
            WHERE event_id = ?
            """,
            (payload["event_id"],),
        ).fetchone()
    finally:
        connection.close()

    assert json.loads(event["payload_json"]) == payload
    assert json.loads(event["missing_fields_json"]) == ["heart_rate"]
    assert event["spo2_assessment"] == "below_threshold"

    assert alert["clinician_id"] == "CL003"
    assert alert["spo2_value"] == 89
    assert alert["spo2_min_at_alert"] == 90
    assert alert["status"] == "open"


def test_identical_retry_does_not_create_a_second_alert(
    temporary_database, payload
):
    first = save(payload)
    retry = save(payload)

    assert first["already_stored"] is False
    assert retry["already_stored"] is True
    assert retry["rule_alert_created"] is True

    connection = database.get_connection()

    try:
        event_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_readings"
        ).fetchone()[0]

        alert_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_rule_alerts"
        ).fetchone()[0]
    finally:
        connection.close()

    assert event_count == 1
    assert alert_count == 1


def test_changed_payload_with_same_id_is_rejected(
    temporary_database, payload
):
    save(payload)

    changed = dict(payload)
    changed["spo2"] = 88

    with pytest.raises(EventConflictError):
        save(changed)

    connection = database.get_connection()

    try:
        row = connection.execute(
            """
            SELECT payload_json
            FROM incomplete_readings
            WHERE event_id = ?
            """,
            (payload["event_id"],),
        ).fetchone()
    finally:
        connection.close()

    assert json.loads(row["payload_json"])["spo2"] == 89


def test_alert_storage_failure_rolls_back_event(
    temporary_database, payload
):
    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                CREATE TRIGGER reject_incomplete_alert
                BEFORE INSERT ON incomplete_rule_alerts
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated alert storage failure');
                END
                """
            )
    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        save(payload)

    connection = database.get_connection()

    try:
        event_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_readings"
        ).fetchone()[0]

        alert_count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_rule_alerts"
        ).fetchone()[0]
    finally:
        connection.close()

    assert event_count == 0
    assert alert_count == 0