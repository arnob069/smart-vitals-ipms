import json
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


class FakeResponse:
    """Small simulated HTTP response for testing the feed."""

    def __init__(self, status, body):
        self.status = status
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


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


def test_confirmed_identical_retry_removes_reading(queue, monkeypatch):
    feed.queue_reading(sample_reading())

    body = json.dumps(
        {
            "event_id": "TEST-EVENT",
            "stored": True,
            "already_stored": True,
        }
    ).encode("utf-8")

    monkeypatch.setattr(
        feed,
        "urlopen",
        lambda request, timeout: FakeResponse(200, body),
    )

    feed.retry_pending()

    assert feed.pending_count() == 0


@pytest.mark.parametrize(
    "body",
    [
        {
            "event_id": "OTHER-EVENT",
            "stored": True,
            "already_stored": True,
        },
        {
            "event_id": "TEST-EVENT",
            "stored": True,
        },
        {
            "event_id": "TEST-EVENT",
            "stored": False,
            "already_stored": True,
        },
    ],
)
def test_unconfirmed_retry_stays_queued(queue, monkeypatch, body):
    feed.queue_reading(sample_reading())

    response_body = json.dumps(body).encode("utf-8")

    monkeypatch.setattr(
        feed,
        "urlopen",
        lambda request, timeout: FakeResponse(200, response_body),
    )

    feed.retry_pending()

    assert feed.pending_count() == 1


def test_unreadable_retry_response_stays_queued(queue, monkeypatch):
    feed.queue_reading(sample_reading())

    monkeypatch.setattr(
        feed,
        "urlopen",
        lambda request, timeout: FakeResponse(200, b"not-json"),
    )

    feed.retry_pending()

    assert feed.pending_count() == 1