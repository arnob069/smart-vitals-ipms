import pytest
from fastapi.testclient import TestClient

import app.database as database
import app.main as main


@pytest.fixture
def client(tmp_path, monkeypatch, ingestion_headers):
    """Use an isolated database for retry tests."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "reading_retry_test.db",
    )

    database.initialize_database()

    connection = database.get_connection()

    try:
        with connection:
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

    # Fix the prediction so the tests focus on retry behaviour.
    monkeypatch.setattr(main, "classify_reading", lambda reading: "Critical")

    with TestClient(main.app, headers=ingestion_headers) as test_client:
        yield test_client


@pytest.fixture
def reading():
    return {
        "event_id": "RETRY-TEST-001",
        "patient_id": "P001",
        "timestamp": "2026-11-10T12:00:00+00:00",
        "heart_rate": 70,
        "spo2": 87,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }


def test_identical_retry_is_confirmed_without_duplicate(client, reading):
    first = client.post("/readings", json=reading)
    retry = client.post("/readings", json=reading)

    assert first.status_code == 201
    assert retry.status_code == 200
    assert retry.json()["event_id"] == reading["event_id"]
    assert retry.json()["already_stored"] is True

    connection = database.get_connection()

    try:
        reading_count = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()[0]

        alert_count = connection.execute(
            "SELECT COUNT(*) FROM alerts WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()[0]
    finally:
        connection.close()

    assert reading_count == 1
    assert alert_count == 1


@pytest.mark.parametrize(
    ("field", "changed_value"),
    [
        ("patient_id", "P002"),
        ("timestamp", "2026-11-10T12:01:00+00:00"),
        ("heart_rate", 71),
        ("spo2", 95),
        ("systolic_bp", 110),
        ("diastolic_bp", 73),
        ("temperature", 36.4),
    ],
)
def test_same_event_id_with_different_reading_is_rejected(
    client, reading, field, changed_value
):
    first = client.post("/readings", json=reading)

    changed_reading = dict(reading)
    changed_reading[field] = changed_value

    conflict = client.post("/readings", json=changed_reading)

    assert first.status_code == 201
    assert conflict.status_code == 409

    connection = database.get_connection()

    try:
        stored = connection.execute(
            """
            SELECT patient_id, timestamp, heart_rate, spo2,
                   systolic_bp, diastolic_bp, temperature
            FROM readings
            WHERE event_id = ?
            """,
            (reading["event_id"],),
        ).fetchone()

        reading_count = connection.execute(
            "SELECT COUNT(*) FROM readings WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()[0]

        alert_count = connection.execute(
            "SELECT COUNT(*) FROM alerts WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()[0]
    finally:
        connection.close()

    assert stored["patient_id"] == "P001"
    assert stored["timestamp"] == "2026-11-10T12:00:00+00:00"
    assert stored["heart_rate"] == 70
    assert stored["spo2"] == 87
    assert stored["systolic_bp"] == 109
    assert stored["diastolic_bp"] == 72
    assert stored["temperature"] == 36.3
    assert reading_count == 1
    assert alert_count == 1


def test_equivalent_timezone_retry_is_confirmed(client, reading):
    first = client.post("/readings", json=reading)

    equivalent_reading = dict(reading)
    equivalent_reading["timestamp"] = "2026-11-10T13:00:00+01:00"

    retry = client.post("/readings", json=equivalent_reading)

    assert first.status_code == 201
    assert retry.status_code == 200
    assert retry.json()["already_stored"] is True
def test_ingestion_routes_require_configured_key(client, reading, monkeypatch):
    key = client.headers["X-Ingestion-Key"]
    prediction = {
        **{field: reading[field] for field in (
            "heart_rate", "spo2", "systolic_bp", "diastolic_bp", "temperature", "glucose"
        )},
        "diabetic": 0,
        "risk_group": "Low",
    }

    for route, payload in (("/readings", reading), ("/predict", prediction)):
        client.headers.pop("X-Ingestion-Key", None)
        assert client.post(route, json=payload).status_code == 401
        client.headers["X-Ingestion-Key"] = "invalid-test-key"
        assert client.post(route, json=payload).status_code == 401
        client.headers["X-Ingestion-Key"] = key
        with monkeypatch.context() as config:
            config.delenv("SMART_VITALS_INGESTION_KEY")
            assert client.post(route, json=payload).status_code == 503

    assert client.get("/health").status_code == 200
    assert client.post("/predict", json=prediction).status_code == 200
    assert client.post("/readings", json=reading).status_code == 201
