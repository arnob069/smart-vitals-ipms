import pytest

import app.database as database
import app.reading_store as reading_store


@pytest.fixture
def threshold_database(tmp_path, monkeypatch):
    """Create an isolated database for threshold alert tests."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "threshold_alerts_test.db",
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


def make_reading(event_id, spo2, prediction):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": "2026-11-13T10:00:00+00:00",
        "received_at": "2026-11-13T10:00:01+00:00",
        "diabetic": 0,
        "risk_group": "Low",
        "heart_rate": 70,
        "spo2": spo2,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
        "prediction": prediction,
    }


def set_threshold(value):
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


def get_alerts(event_id):
    connection = database.get_connection()

    try:
        return connection.execute(
            """
            SELECT event_id, clinician_id, status
            FROM alerts
            WHERE event_id = ?
            """,
            (event_id,),
        ).fetchall()
    finally:
        connection.close()


def test_reading_below_threshold_creates_alert(threshold_database):
    set_threshold(90)
    reading_store.save_reading(make_reading("BELOW", 89, "Normal"))

    alerts = get_alerts("BELOW")

    assert len(alerts) == 1
    assert alerts[0]["clinician_id"] == "CL003"
    assert alerts[0]["status"] == "open"


@pytest.mark.parametrize("spo2", [90, 91])
def test_reading_at_or_above_threshold_does_not_create_threshold_alert(
    threshold_database, spo2
):
    set_threshold(90)
    reading_store.save_reading(make_reading("NOT-BELOW", spo2, "Normal"))

    assert len(get_alerts("NOT-BELOW")) == 0


def test_critical_prediction_still_creates_alert(threshold_database):
    set_threshold(90)
    reading_store.save_reading(make_reading("CRITICAL", 95, "Critical"))

    assert len(get_alerts("CRITICAL")) == 1


def test_both_conditions_create_only_one_alert(threshold_database):
    set_threshold(90)
    reading_store.save_reading(make_reading("BOTH", 89, "Critical"))

    assert len(get_alerts("BOTH")) == 1


def test_no_threshold_preserves_existing_normal_behaviour(threshold_database):
    reading_store.save_reading(make_reading("NO-THRESHOLD", 89, "Normal"))

    assert len(get_alerts("NO-THRESHOLD")) == 0