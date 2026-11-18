from urllib.error import HTTPError, URLError

from fastapi.testclient import TestClient

import app.database as database
import app.main as main
import simulator.live_feed as feed


def test_lost_response_retry_confirms_one_reading_and_alert(
    tmp_path, monkeypatch, ingestion_headers
):
    """Simulate a stored reading whose first response is lost."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test_main.db",
    )
    monkeypatch.setattr(
        feed,
        "QUEUE_FILE",
        tmp_path / "test_queue.db",
    )

    database.initialize_database()
    feed.initialize_queue()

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

    # Fix the prediction so this test focuses on storage and retry behaviour.
    monkeypatch.setattr(main, "classify_reading", lambda reading: "Critical")

    reading = {
        "event_id": "LOST-RESPONSE-001",
        "patient_id": "P001",
        "timestamp": "2026-11-10T12:00:00+00:00",
        "heart_rate": 70,
        "spo2": 87,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 36.3,
        "glucose": None,
    }

    feed.queue_reading(reading)
    responses = []

    with TestClient(main.app, headers=ingestion_headers) as client:

        def simulate_delivery(payload):
            response = client.post("/readings", json=payload)
            responses.append(response.status_code)

            if len(responses) == 1:
                # The API stored the reading, but the response was lost.
                raise URLError("Simulated lost response")

            if response.status_code == 409:
                raise HTTPError(
                    url=feed.API_URL,
                    code=409,
                    msg="Conflict",
                    hdrs=None,
                    fp=None,
                )

            if response.status_code == 200:
                body = response.json()

                if (
                    body.get("event_id") == payload["event_id"]
                    and body.get("stored") is True
                    and body.get("already_stored") is True
                ):
                    return 200

                return None

            return response.status_code

        monkeypatch.setattr(feed, "send_reading", simulate_delivery)

        # The API stores the event, but the feed sees a connection error.
        feed.retry_pending()

        assert responses == [201]
        assert feed.pending_count() == 1

        # The API confirms the identical retry, so the queue removes it.
        feed.retry_pending()

        assert responses == [201, 200]
        assert feed.pending_count() == 0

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