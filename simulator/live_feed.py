"""Send synthetic readings and retain events that need retry or review."""

import argparse
import csv
import json
import os
import random
import sqlite3
import time
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from simulator.generate_ml_readings import generate_vitals


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PATIENT_FILE = PROJECT_ROOT / "data" / "synthetic_patients.csv"
QUEUE_FILE = PROJECT_ROOT / "data" / "feed_queue.db"
API_URL = "http://127.0.0.1:8000/readings"

PATIENT_LIMIT = 3
ROUNDS = 2
INTERVAL_SECONDS = 5

GENERIC_REVIEW_REASON = "HTTP 422: reading rejected"

# Only recognised field names may be included in the review reason.
READING_FIELDS = {
    "event_id",
    "patient_id",
    "timestamp",
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "temperature",
    "glucose",
}


def initialize_queue():
    """Create the queue and review tables if they do not exist."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_readings (
                event_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS review_readings (
                event_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                reason TEXT NOT NULL
            )
            """
        )


def load_patients():
    """Load the first few synthetic patient profiles."""
    with PATIENT_FILE.open(newline="", encoding="utf-8") as file:
        patients = list(csv.DictReader(file))

    if not patients:
        raise ValueError("No patient profiles were found.")

    return patients[:PATIENT_LIMIT]


def make_reading(patient, rng):
    """Create one synthetic reading with a unique event ID."""
    diabetic = int(patient["diabetic"]) == 1

    heart_rate, spo2, systolic, diastolic, temperature, glucose = (
        generate_vitals(patient["risk_group"], diabetic, rng)
    )

    return {
        "event_id": f"LIVE-{uuid.uuid4()}",
        "patient_id": patient["patient_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "heart_rate": heart_rate,
        "spo2": spo2,
        "systolic_bp": systolic,
        "diastolic_bp": diastolic,
        "temperature": temperature,
        "glucose": glucose,
    }


def queue_reading(reading):
    """Save a reading locally before attempting to send it."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        connection.execute(
            "INSERT INTO pending_readings (event_id, payload) VALUES (?, ?)",
            (reading["event_id"], json.dumps(reading)),
        )


def send_reading(reading):
    """Send a reading and verify any already-stored confirmation."""
    headers = {"Content-Type": "application/json"}
    key = os.environ.get("SMART_VITALS_INGESTION_KEY")
    if key:
        headers["X-Ingestion-Key"] = key

    request = Request(
        API_URL,
        data=json.dumps(reading).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    with urlopen(request, timeout=10) as response:
        if response.status != 200:
            return response.status

        try:
            body = json.loads(response.read().decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return None

        if (
            isinstance(body, dict)
            and body.get("event_id") == reading["event_id"]
            and body.get("stored") is True
            and body.get("already_stored") is True
        ):
            return 200

        return None


def validation_reason(error):
    """Summarise recognised 422 responses without copying reading values."""
    try:
        raw_body = error.read(8193)

        if not raw_body or len(raw_body) > 8192:
            return GENERIC_REVIEW_REASON

        body = json.loads(raw_body.decode("utf-8"))
    except (AttributeError, OSError, UnicodeDecodeError, ValueError):
        return GENERIC_REVIEW_REASON

    if not isinstance(body, dict):
        return GENERIC_REVIEW_REASON

    detail = body.get("detail")

    if detail == "Glucose is required for a diabetic patient":
        return "HTTP 422: glucose is required for a diabetic patient"

    if not isinstance(detail, list):
        return GENERIC_REVIEW_REASON

    missing_fields = set()
    invalid_fields = set()

    for item in detail:
        if not isinstance(item, dict):
            continue

        location = item.get("loc")

        if (
            isinstance(location, list)
            and len(location) == 2
            and location[0] == "body"
            and isinstance(location[1], str)
            and location[1] in READING_FIELDS
        ):
            if item.get("type") == "missing":
                missing_fields.add(location[1])
            elif item.get("type") in (
                "greater_than", "greater_than_equal", "less_than",
                "less_than_equal", "finite_number", "float_parsing", "float_type",
                "datetime_parsing", "datetime_from_date_parsing",
                "timezone_aware",
            ):
                invalid_fields.add(location[1])

    if missing_fields:
        fields = ", ".join(sorted(missing_fields))
        return f"HTTP 422: missing required field(s): {fields}"

    if invalid_fields:
        fields = ", ".join(sorted(invalid_fields))
        return f"HTTP 422: invalid measurement or timestamp field(s): {fields}"

    return GENERIC_REVIEW_REASON


def move_to_review(event_id, reason):
    """Move a pending event and its payload to review in one transaction."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        result = connection.execute(
            """
            INSERT INTO review_readings (event_id, payload, reason)
            SELECT event_id, payload, ?
            FROM pending_readings
            WHERE event_id = ?
            """,
            (reason, event_id),
        )

        if result.rowcount != 1:
            raise ValueError("Pending event could not be moved to review")

        connection.execute(
            "DELETE FROM pending_readings WHERE event_id = ?",
            (event_id,),
        )


def requeue_review(event_id):
    """Move one review item back to pending without changing its payload."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        result = connection.execute(
            """
            INSERT INTO pending_readings (event_id, payload)
            SELECT event_id, payload
            FROM review_readings
            WHERE event_id = ?
            """,
            (event_id,),
        )

        if result.rowcount == 0:
            return False

        connection.execute(
            "DELETE FROM review_readings WHERE event_id = ?",
            (event_id,),
        )

    return True


def retry_pending():
    """Try queued readings once and preserve events needing attention."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        rows = connection.execute(
            "SELECT event_id, payload FROM pending_readings ORDER BY rowid"
        ).fetchall()

    for event_id, payload in rows:
        reading = json.loads(payload)

        try:
            status = send_reading(reading)

            if status in (200, 201):
                with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
                    connection.execute(
                        "DELETE FROM pending_readings WHERE event_id = ?",
                        (event_id,),
                    )

                if status == 201:
                    print(f"{event_id}: HTTP 201; removed from queue")
                else:
                    print(
                        f"{event_id}: already stored and confirmed; "
                        "removed from queue"
                    )
            else:
                print(f"{event_id}: unconfirmed response; kept in queue")

        except HTTPError as error:
            if error.code == 422:
                reason = validation_reason(error)

                try:
                    move_to_review(event_id, reason)
                    print(f"{event_id}: {reason}; moved to review")
                except (sqlite3.Error, ValueError) as move_error:
                    print(
                        f"{event_id}: could not move to review; "
                        f"kept in queue ({move_error})"
                    )
            else:
                print(f"{event_id}: HTTP {error.code}; kept in queue")

        except (URLError, TimeoutError, OSError) as error:
            print(f"{event_id}: connection error; kept in queue ({error})")


def pending_count():
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        return connection.execute(
            "SELECT COUNT(*) FROM pending_readings"
        ).fetchone()[0]


def review_count():
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        return connection.execute(
            "SELECT COUNT(*) FROM review_readings"
        ).fetchone()[0]


def show_review_items():
    """Show synthetic events awaiting operator review."""
    with closing(sqlite3.connect(QUEUE_FILE)) as connection, connection:
        rows = connection.execute(
            """
            SELECT event_id, payload, reason
            FROM review_readings
            ORDER BY rowid
            """
        ).fetchall()

    if not rows:
        print("No readings are awaiting review.")
        return

    for event_id, payload, reason in rows:
        print(f"\nEvent ID: {event_id}")
        print(f"Reason: {reason}")
        print(f"Payload: {payload}")


def main():
    parser = argparse.ArgumentParser(description="Synthetic timed feed")

    mode = parser.add_mutually_exclusive_group()

    mode.add_argument(
        "--retry-only",
        action="store_true",
        help="Retry queued readings without generating new ones",
    )

    mode.add_argument(
        "--review-only",
        action="store_true",
        help="Show synthetic readings awaiting operator review",
    )

    mode.add_argument(
        "--requeue",
        metavar="EVENT_ID",
        help="Move one review event back to pending without sending it",
    )

    args = parser.parse_args()
    if not (args.review_only or args.requeue is not None):
        if not os.environ.get("SMART_VITALS_INGESTION_KEY"):
            parser.error("Set SMART_VITALS_INGESTION_KEY before sending readings.")

    initialize_queue()

    if args.review_only:
        show_review_items()
        return

    if args.requeue is not None:
        try:
            moved = requeue_review(args.requeue)
        except sqlite3.IntegrityError:
            print(
                f"{args.requeue}: could not requeue because the event ID "
                "already exists in pending; review item preserved"
            )
            return

        if moved:
            print(
                f"{args.requeue}: moved from review to pending; "
                "not sent yet"
            )
        else:
            print(f"{args.requeue}: review item not found")

        print(f"Readings still queued: {pending_count()}")
        print(f"Readings awaiting review: {review_count()}")
        return

    if args.retry_only:
        print(f"Retrying {pending_count()} queued reading(s).")
        retry_pending()
        print(f"Readings still queued: {pending_count()}")
        print(f"Readings awaiting review: {review_count()}")
        return

    patients = load_patients()
    rng = random.Random()

    print(f"Starting feed for {len(patients)} synthetic patients.")
    print(f"Already queued: {pending_count()}")
    print(f"Awaiting review: {review_count()}")

    for round_number in range(1, ROUNDS + 1):
        print(f"\nRound {round_number} of {ROUNDS}")

        for patient in patients:
            reading = make_reading(patient, rng)
            queue_reading(reading)
            print(f"Queued {reading['patient_id']}: {reading['event_id']}")

        retry_pending()

        if round_number < ROUNDS:
            print(f"Waiting {INTERVAL_SECONDS} seconds...")
            time.sleep(INTERVAL_SECONDS)

    print(f"\nFinished. Readings still queued: {pending_count()}")
    print(f"Readings awaiting review: {review_count()}")


if __name__ == "__main__":
    main()
