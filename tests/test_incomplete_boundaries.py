"""Additional incomplete-event storage and event-ID checks.

These tests use temporary databases and synthetic values.
The cross-table conflict test is expected to fail until complete-reading
storage is updated to check IDs already used by incomplete events.
"""

import sqlite3

import pytest

import app.database as database
import app.reading_store as reading_store
from app.incomplete_store import save_incomplete_reading


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "incomplete_boundaries_test.db",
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


def make_incomplete(spo2=89):
    return {
        "event_id": "BOUNDARY-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": spo2,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }


def save_incomplete(payload):
    return save_incomplete_reading(
        payload=payload,
        missing_fields=["heart_rate"],
        received_at="2026-11-17T00:00:01+00:00",
    )


def make_complete(event_id):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "received_at": "2026-11-17T00:00:02+00:00",
        "diabetic": 0,
        "risk_group": "Low",
        "heart_rate": 70,
        "spo2": 89,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
        "prediction": "Normal",
    }


def test_no_threshold_is_recorded_without_rule_alert(temporary_database):
    result = save_incomplete(make_incomplete())

    assert result["spo2_assessment"] == "no_threshold"
    assert result["rule_alert_created"] is False

    connection = database.get_connection()

    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM incomplete_rule_alerts"
        ).fetchone()[0]
    finally:
        connection.close()

    assert count == 0


def test_equal_to_threshold_does_not_create_rule_alert(temporary_database):
    connection = database.get_connection()

    try:
        with connection:
            connection.execute(
                """
                INSERT INTO patient_thresholds (patient_id, spo2_min)
                VALUES (?, ?)
                """,
                ("P001", 90),
            )
    finally:
        connection.close()

    result = save_incomplete(make_incomplete(spo2=90))

    assert result["spo2_assessment"] == "at_or_above_threshold"
    assert result["rule_alert_created"] is False


def test_complete_reading_cannot_reuse_incomplete_event_id(
    temporary_database,
):
    save_incomplete(make_incomplete())

    # A complete reading with the same ID must not be stored as a
    # second event. This check is not implemented yet.
    with pytest.raises(sqlite3.IntegrityError):
        reading_store.save_reading(make_complete("BOUNDARY-001"))

    connection = database.get_connection()

    try:
        incomplete_count = connection.execute(
            """
            SELECT COUNT(*) FROM incomplete_readings
            WHERE event_id = ?
            """,
            ("BOUNDARY-001",),
        ).fetchone()[0]

        complete_count = connection.execute(
            """
            SELECT COUNT(*) FROM readings
            WHERE event_id = ?
            """,
            ("BOUNDARY-001",),
        ).fetchone()[0]
    finally:
        connection.close()

    assert incomplete_count == 1
    assert complete_count == 0