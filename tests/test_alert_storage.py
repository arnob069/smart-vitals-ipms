import sqlite3

import pytest

import app.database as database
import app.reading_store as reading_store


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    database_path = tmp_path / "test_alerts.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)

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
                VALUES ('P001', 50, 0, 0, 0, 0, 'CL003', 'Low')
                """
            )
    finally:
        connection.close()

    return database_path


def make_reading(event_id, prediction):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": "2026-11-10T10:00:00+00:00",
        "received_at": "2026-11-10T10:00:01+00:00",
        "diabetic": 0,
        "risk_group": "Low",
        "heart_rate": 70,
        "spo2": 96,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
        "prediction": prediction,
    }


def test_critical_reading_creates_linked_alert(temporary_database):
    reading_store.save_reading(make_reading("CRITICAL-001", "Critical"))

    connection = database.get_connection()
    try:
        row = connection.execute(
            """
            SELECT a.event_id, a.clinician_id, a.status,
                   r.patient_id, r.timestamp, r.heart_rate, r.spo2
            FROM alerts AS a
            JOIN readings AS r ON r.event_id = a.event_id
            WHERE a.event_id = ?
            """,
            ("CRITICAL-001",),
        ).fetchone()
    finally:
        connection.close()

    assert row is not None
    assert row["clinician_id"] == "CL003"
    assert row["status"] == "open"
    assert row["patient_id"] == "P001"
    assert row["timestamp"] == "2026-11-10T10:00:00+00:00"
    assert row["heart_rate"] == 70
    assert row["spo2"] == 96


@pytest.mark.parametrize("prediction", ["Normal", "Warning"])
def test_noncritical_reading_does_not_create_alert(
    temporary_database, prediction
):
    reading_store.save_reading(make_reading("NONCRITICAL-001", prediction))

    connection = database.get_connection()
    try:
        readings = connection.execute(
            "SELECT COUNT(*) FROM readings"
        ).fetchone()[0]
        alerts = connection.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]
    finally:
        connection.close()

    assert readings == 1
    assert alerts == 0


def test_duplicate_event_does_not_create_second_alert(temporary_database):
    reading = make_reading("DUPLICATE-001", "Critical")
    reading_store.save_reading(reading)

    with pytest.raises(sqlite3.IntegrityError):
        reading_store.save_reading(reading)

    connection = database.get_connection()
    try:
        readings = connection.execute(
            "SELECT COUNT(*) FROM readings"
        ).fetchone()[0]
        alerts = connection.execute(
            "SELECT COUNT(*) FROM alerts"
        ).fetchone()[0]
    finally:
        connection.close()

    assert readings == 1
    assert alerts == 1


def test_failed_alert_insert_rolls_back_reading(temporary_database):
    connection = database.get_connection()
    try:
        with connection:
            connection.execute(
                """
                CREATE TRIGGER reject_test_alert
                BEFORE INSERT ON alerts
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated alert failure');
                END
                """
            )
    finally:
        connection.close()

    with pytest.raises(sqlite3.IntegrityError):
        reading_store.save_reading(make_reading("ROLLBACK-001", "Critical"))

    connection = database.get_connection()
    try:
        readings = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE event_id = ?",
            ("ROLLBACK-001",),
        ).fetchone()[0]
        alerts = connection.execute(
            "SELECT COUNT(*) FROM alerts WHERE event_id = ?",
            ("ROLLBACK-001",),
        ).fetchone()[0]
    finally:
        connection.close()

    assert readings == 0
    assert alerts == 0