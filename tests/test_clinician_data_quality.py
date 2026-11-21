import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import app.database as database
import app.main as api
from app.auth import hash_password
from app.main import app
from app.reading_quality import reading_review_flags, receipt_timing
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

AUDIT_RECEIPT = datetime(2026, 11, 20, 12, 21, 46, 536719, tzinfo=timezone.utc)
AUDIT_OLD = "2020-11-20T12:21:46.536719+00:00"
ASSIGNED = ("CL003", "test-password-three")
OTHER = ("CL001", "test-password-one")
CRITICAL_EXAMPLE = {
    "heart_rate": 69, "spo2": 87, "systolic_bp": 115,
    "diastolic_bp": 66, "temperature": 36.3,
}


@pytest.fixture
def clock(monkeypatch):
    class Clock(datetime):
        receipt = AUDIT_RECEIPT

        @classmethod
        def now(cls, tz=None):
            return cls.receipt.astimezone(tz)

    monkeypatch.setattr(api, "datetime", Clock)
    return Clock


def audit_reading(event_id, **changes):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": AUDIT_RECEIPT.isoformat(),
        "heart_rate": 70, "spo2": 96, "systolic_bp": 109,
        "diastolic_bp": 72, "temperature": 37.2,
        **changes,
    }


def get_review(client, auth=ASSIGNED):
    response = client.get("/clinician/reading-quality", auth=auth)
    assert response.status_code == 200
    return response.json()["issues"]


def test_accepted_quality_requires_auth_and_survives_missing_feed_queue(
    client, clock, ingestion_headers, tmp_path, monkeypatch,
):
    monkeypatch.setattr(feed, "QUEUE_FILE", tmp_path / "missing_queue.db")
    reading = audit_reading("QUALITY-TEMP", temperature=-50)

    assert client.post("/readings", json=reading).status_code == 401
    assert client.post("/readings", json=reading, headers=ingestion_headers).status_code == 201
    assert client.get("/clinician/reading-quality").status_code == 401
    assert get_review(client, OTHER) == []
    issues = get_review(client)
    assert [(issue["field"], issue["value"]) for issue in issues] == [("temperature", -50)]
    assert client.get("/clinician/data-quality", auth=ASSIGNED).status_code == 503


def test_review_preserves_audit_extremes_and_predictions(client, clock, ingestion_headers):
    cases = [
        ("hr-400", "heart_rate", 400, "Critical"),
        ("hr-low", "heart_rate", 0.1, "Normal"),
        ("temp-low", "temperature", -50, "Normal"),
        ("temp-high", "temperature", 900, "Critical"),
        ("bp-high", "systolic_bp", 5000, "Critical"),
    ]
    for event_id, field, value, prediction in cases:
        response = client.post(
            "/readings", json=audit_reading(event_id, **{field: value}),
            headers=ingestion_headers,
        )
        assert response.status_code == 201
        assert response.json()["prediction"] == prediction

    rejected = client.post(
        "/readings", json=audit_reading("spo2-invalid", spo2=150), headers=ingestion_headers,
    )
    assert rejected.status_code == 422
    assert rejected.json()["detail"][0]["loc"] == ["body", "spo2"]
    issues = {row["event_id"]: row for row in get_review(client)}
    assert set(issues) == {case[0] for case in cases}

    with closing(database.get_connection()) as connection:
        assert connection.execute("SELECT count(*) FROM readings").fetchone()[0] == len(cases)
        assert connection.execute("SELECT count(*) FROM alerts").fetchone()[0] == 3

    history = client.get("/clinician/patients/P001/history", auth=ASSIGNED).json()["readings"]
    stored = {row["event_id"]: row for row in history}
    for event_id, field, value, prediction in cases:
        assert issues[event_id]["kind"] == "unusual_value"
        assert issues[event_id]["field"] == field
        assert issues[event_id]["value"] == stored[event_id][field] == value
        assert issues[event_id]["reason"].startswith("Outside the demo review range")
        assert (stored[event_id]["alert_status"] == "open") == (prediction == "Critical")


@pytest.mark.parametrize("field,lower,upper", [
    ("heart_rate", 20, 250),
    ("spo2", 50, 100),
    ("systolic_bp", 40, 300),
    ("diastolic_bp", 20, 200),
    ("temperature", 25, 45),
])
def test_inclusive_review_range_boundaries(field, lower, upper):
    for value in (lower, upper, None):
        assert reading_review_flags({field: value}, "within_window") == []
    for value in (lower - 0.1, upper + 0.1):
        flags = reading_review_flags({field: value}, "within_window")
        assert [(flag["field"], flag["value"]) for flag in flags] == [(field, value)]


def test_delayed_complete_normal_and_critical_remain_visible(client, clock, ingestion_headers):
    for event_id, timestamp, vitals, prediction in [
        ("old-normal", AUDIT_OLD, {}, "Normal"),
        ("old-critical", AUDIT_OLD, CRITICAL_EXAMPLE, "Critical"),
        ("on-time-critical", AUDIT_RECEIPT.isoformat(), CRITICAL_EXAMPLE, "Critical"),
    ]:
        response = client.post(
            "/readings", json=audit_reading(event_id, timestamp=timestamp, **vitals),
            headers=ingestion_headers,
        )
        assert response.status_code == 201
        assert response.json()["prediction"] == prediction

    review = get_review(client)
    assert {(row["event_id"], row["kind"], row["field"]) for row in review} == {
        ("old-normal", "delayed", "timestamp"), ("old-critical", "delayed", "timestamp"),
    }

    alerts = client.get("/clinician/alerts", auth=ASSIGNED).json()["alerts"]
    assert {row["event_id"]: row["arrival_status"] for row in alerts} == {
        "old-critical": "delayed", "on-time-critical": "within_window",
    }
    old_alert = next(row for row in alerts if row["event_id"] == "old-critical")
    assert old_alert["status"] == "open"
    assert old_alert["timestamp"] == AUDIT_OLD
    assert old_alert["received_at"] == old_alert["created_at"] == AUDIT_RECEIPT.isoformat()
    assert client.post("/clinician/alerts/old-critical/acknowledge", auth=ASSIGNED).status_code == 200

    history = client.get("/clinician/patients/P001/history", auth=ASSIGNED).json()["readings"]
    normal = next(row for row in history if row["event_id"] == "old-normal")
    assert normal["arrival_status"] == "delayed"
    assert normal["alert_status"] is None


def test_freshness_boundary_uses_original_receipt_even_after_late_retry(
    client, clock, ingestion_headers,
):
    boundary = timedelta(seconds=15)
    for event_id, elapsed, expected in [
        ("on-boundary", boundary, "within_window"),
        ("past-boundary", boundary + timedelta(microseconds=1), "delayed"),
    ]:
        timestamp = (AUDIT_RECEIPT - elapsed).isoformat()
        reading = audit_reading(event_id, timestamp=timestamp, **CRITICAL_EXAMPLE)
        response = client.post("/readings", json=reading, headers=ingestion_headers)
        assert response.status_code == 201

        clock.receipt += timedelta(minutes=1)
        retry = client.post("/readings", json=reading, headers=ingestion_headers)
        assert retry.status_code == 200
        assert retry.json()["already_stored"] is True
        clock.receipt = AUDIT_RECEIPT

        alerts = client.get("/clinician/alerts", auth=ASSIGNED).json()["alerts"]
        matching = [alert for alert in alerts if alert["event_id"] == event_id]
        assert len(matching) == 1
        assert matching[0]["arrival_status"] == expected
        assert matching[0]["received_at"] == AUDIT_RECEIPT.isoformat()

    assert [row["event_id"] for row in get_review(client)] == ["past-boundary"]
    assert receipt_timing("2020-11-20T00:00:00", AUDIT_RECEIPT.isoformat()) == {
        "arrival_status": "unknown", "receipt_delay_seconds": None,
    }


def test_delayed_incomplete_reading_preserves_rule_alert_and_review_on_retry(
    client, clock, ingestion_headers,
):
    threshold = client.put("/clinician/patients/P001/thresholds", auth=ASSIGNED, json={"spo2_min": 90})
    assert threshold.status_code == 200

    reading = audit_reading("old-incomplete", timestamp=AUDIT_OLD, spo2=85, temperature=-50)
    del reading["heart_rate"]
    response = client.post("/readings", json=reading, headers=ingestion_headers)
    assert response.status_code == 201
    assert response.json()["rule_alert_created"] is True
    assert "prediction" not in response.json()
    assert client.post(
        "/readings", json={**reading, "heart_rate": None}, headers=ingestion_headers,
    ).status_code == 200

    assert client.get("/clinician/alerts", auth=ASSIGNED).json()["alerts"] == []
    events = client.get("/clinician/incomplete-events", auth=ASSIGNED).json()["events"]
    assert len(events) == 1
    assert events[0]["arrival_status"] == "delayed"
    assert events[0]["rule_alert_status"] == "open"
    assert events[0]["timestamp"] == AUDIT_OLD
    assert events[0]["received_at"] == AUDIT_RECEIPT.isoformat()

    rows = get_review(client)
    assert [(row["kind"], row["field"], row["value"]) for row in rows] == [
        ("unusual_value", "temperature", -50), ("delayed", "timestamp", None),
    ]
    assert all(row["reading_status"] == "incomplete" for row in rows)
    with closing(database.get_connection()) as connection:
        assert connection.execute("SELECT count(*) FROM incomplete_rule_alerts").fetchone()[0] == 1
