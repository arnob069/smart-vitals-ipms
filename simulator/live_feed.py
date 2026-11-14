"""Send synthetic readings and retain unsent events in a local queue."""

import argparse
import csv
import json
import random
import sqlite3
import time
import uuid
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


def initialize_queue():
    """Create the local queue if it does not exist."""
    with sqlite3.connect(QUEUE_FILE) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS pending_readings (
                event_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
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
    with sqlite3.connect(QUEUE_FILE) as connection:
        connection.execute(
            "INSERT INTO pending_readings (event_id, payload) VALUES (?, ?)",
            (reading["event_id"], json.dumps(reading)),
        )


def send_reading(reading):
    """Send a reading and verify any already-stored confirmation."""
    request = Request(
        API_URL,
        data=json.dumps(reading).encode("utf-8"),
        headers={"Content-Type": "application/json"},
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


def retry_pending():
    """Try queued readings once, retaining unconfirmed events."""
    with sqlite3.connect(QUEUE_FILE) as connection:
        rows = connection.execute(
            "SELECT event_id, payload FROM pending_readings ORDER BY rowid"
        ).fetchall()

    for event_id, payload in rows:
        reading = json.loads(payload)

        try:
            status = send_reading(reading)

            if status in (200, 201):
                with sqlite3.connect(QUEUE_FILE) as connection:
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
            print(f"{event_id}: HTTP {error.code}; kept in queue")

        except (URLError, TimeoutError, OSError) as error:
            print(f"{event_id}: connection error; kept in queue ({error})")


def pending_count():
    with sqlite3.connect(QUEUE_FILE) as connection:
        return connection.execute(
            "SELECT COUNT(*) FROM pending_readings"
        ).fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description="Synthetic timed feed")
    parser.add_argument(
        "--retry-only",
        action="store_true",
        help="Retry queued readings without generating new ones",
    )
    args = parser.parse_args()

    initialize_queue()

    if args.retry_only:
        print(f"Retrying {pending_count()} queued reading(s).")
        retry_pending()
        print(f"Readings still queued: {pending_count()}")
        return

    patients = load_patients()
    rng = random.Random()

    print(f"Starting feed for {len(patients)} synthetic patients.")
    print(f"Already queued: {pending_count()}")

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


if __name__ == "__main__":
    main()