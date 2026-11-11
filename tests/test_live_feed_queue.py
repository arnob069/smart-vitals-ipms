import sqlite3
from urllib.error import HTTPError, URLError

import pytest

import simulator.live_feed as feed


@pytest.fixture
def queue(tmp_path, monkeypatch):
    monkeypatch.setattr(feed, "QUEUE_FILE", tmp_path / "test_queue.db")
    feed.initialize_queue()


def sample_reading(event_id="TEST-EVENT"):
    return {
        "event_id": event_id,
        "patient_id": "P001",
        "timestamp": "2026-11-10T12:00:00+00:00",
        "heart_rate": 70,
        "spo2": 96,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
    }


def test_connection_failure_keeps_reading(queue, monkeypatch):
    feed.queue_reading(sample_reading())

    def fail_to_connect(reading):
        raise URLError("Simulated outage")

    monkeypatch.setattr(feed, "send_reading", fail_to_connect)
    feed.retry_pending()

    assert feed.pending_count() == 1


def test_confirmed_success_removes_reading(queue, monkeypatch):
    feed.queue_reading(sample_reading())
    sent = []

    def succeed(reading):
        sent.append(reading)
        return 201

    monkeypatch.setattr(feed, "send_reading", succeed)
    feed.retry_pending()

    assert sent[0]["event_id"] == "TEST-EVENT"
    assert feed.pending_count() == 0


def test_conflict_keeps_reading_for_review(queue, monkeypatch):
    feed.queue_reading(sample_reading())

    def conflict(reading):
        raise HTTPError(
            url=feed.API_URL,
            code=409,
            msg="Conflict",
            hdrs=None,
            fp=None,
        )

    monkeypatch.setattr(feed, "send_reading", conflict)
    feed.retry_pending()

    assert feed.pending_count() == 1


def test_queue_survives_reopening(queue):
    feed.queue_reading(sample_reading())

    with sqlite3.connect(feed.QUEUE_FILE) as connection:
        row = connection.execute(
            "SELECT event_id FROM pending_readings"
        ).fetchone()

    assert row[0] == "TEST-EVENT"