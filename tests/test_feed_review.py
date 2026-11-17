import json
import sqlite3
from urllib.error import HTTPError

import pytest

import simulator.live_feed as feed


@pytest.fixture
def queue(tmp_path, monkeypatch):
    """Use a temporary queue so the live queue is not changed."""
    monkeypatch.setattr(
        feed,
        "QUEUE_FILE",
        tmp_path / "review_test.db",
    )
    feed.initialize_queue()


def incomplete_reading():
    """Synthetic reading with the required heart_rate field missing."""
    return {
        "event_id": "REVIEW-TEST-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "spo2": 85,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.0,
        "glucose": None,
    }


def reject_reading(payload):
    """Simulate an HTTP 422 response from the API."""
    raise HTTPError(
        url=feed.API_URL,
        code=422,
        msg="Unprocessable Content",
        hdrs=None,
        fp=None,
    )


def test_422_moves_event_to_review_without_losing_payload(
    queue, monkeypatch
):
    reading = incomplete_reading()
    feed.queue_reading(reading)

    monkeypatch.setattr(feed, "send_reading", reject_reading)
    feed.retry_pending()

    assert feed.pending_count() == 0
    assert feed.review_count() == 1

    with sqlite3.connect(feed.QUEUE_FILE) as connection:
        row = connection.execute(
            """
            SELECT event_id, payload, reason
            FROM review_readings
            WHERE event_id = ?
            """,
            (reading["event_id"],),
        ).fetchone()

    assert row is not None
    assert row[0] == reading["event_id"]
    assert json.loads(row[1]) == reading
    assert "422" in row[2]


def test_event_for_review_is_not_retried_as_pending(queue, monkeypatch):
    feed.queue_reading(incomplete_reading())
    attempts = []

    def record_and_reject(payload):
        attempts.append(payload["event_id"])
        reject_reading(payload)

    monkeypatch.setattr(feed, "send_reading", record_and_reject)

    feed.retry_pending()
    feed.retry_pending()

    assert attempts == ["REVIEW-TEST-001"]
    assert feed.pending_count() == 0
    assert feed.review_count() == 1


def test_review_list_survives_reopening(queue, monkeypatch):
    feed.queue_reading(incomplete_reading())

    monkeypatch.setattr(feed, "send_reading", reject_reading)
    feed.retry_pending()

    feed.initialize_queue()

    assert feed.review_count() == 1


def test_failed_move_to_review_keeps_original_pending(queue, monkeypatch):
    """A database failure must not remove the original queued event."""
    reading = incomplete_reading()
    feed.queue_reading(reading)

    with sqlite3.connect(feed.QUEUE_FILE) as connection:
        connection.execute(
            """
            CREATE TRIGGER reject_review_insert
            BEFORE INSERT ON review_readings
            BEGIN
                SELECT RAISE(ABORT, 'Simulated review storage failure');
            END
            """
        )

    monkeypatch.setattr(feed, "send_reading", reject_reading)
    feed.retry_pending()

    assert feed.pending_count() == 1
    assert feed.review_count() == 0

    with sqlite3.connect(feed.QUEUE_FILE) as connection:
        row = connection.execute(
            "SELECT payload FROM pending_readings WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()

    assert row is not None
    assert json.loads(row[0]) == reading


def test_requeue_review_item_preserves_payload(queue, monkeypatch):
    reading = incomplete_reading()
    feed.queue_reading(reading)

    monkeypatch.setattr(feed, "send_reading", reject_reading)
    feed.retry_pending()

    moved = feed.requeue_review(reading["event_id"])

    assert moved is True
    assert feed.pending_count() == 1
    assert feed.review_count() == 0

    with sqlite3.connect(feed.QUEUE_FILE) as connection:
        row = connection.execute(
            "SELECT payload FROM pending_readings WHERE event_id = ?",
            (reading["event_id"],),
        ).fetchone()

    assert row is not None
    assert json.loads(row[0]) == reading


def test_requeue_unknown_event_changes_nothing(queue):
    moved = feed.requeue_review("UNKNOWN-EVENT")

    assert moved is False
    assert feed.pending_count() == 0
    assert feed.review_count() == 0


def test_requeue_conflict_preserves_both_items(queue, monkeypatch):
    """An existing pending event must not overwrite the review item."""
    reading = incomplete_reading()
    feed.queue_reading(reading)

    monkeypatch.setattr(feed, "send_reading", reject_reading)
    feed.retry_pending()

    # Deliberately create the same ID in pending to simulate a conflict.
    feed.queue_reading(reading)

    with pytest.raises(sqlite3.IntegrityError):
        feed.requeue_review(reading["event_id"])

    assert feed.pending_count() == 1
    assert feed.review_count() == 1