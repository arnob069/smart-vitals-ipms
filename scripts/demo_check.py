"""Rehearse the synthetic demo against a fresh database and local HTTP API."""

import os
import socket
import time
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import token_urlsafe
from threading import Thread
from uuid import uuid4

import requests
import uvicorn
from streamlit.testing.v1 import AppTest

from app import database
from app.auth import hash_password
from app.main import app
from simulator import live_feed as feed


ROOT = Path(__file__).resolve().parent.parent


def check(condition, message):
    if not condition:
        raise RuntimeError(message)
    print(f"PASS: {message}")


@contextmanager
def local_api():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                if not thread.is_alive():
                    raise RuntimeError("Demo API stopped during startup")
                time.sleep(0.1)
            else:
                raise RuntimeError("Demo API did not start in ten seconds")
            yield url
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            if thread.is_alive():
                raise RuntimeError("Demo API did not stop cleanly")


def seed(assigned, other):
    database.initialize_database()
    feed.initialize_queue()
    with closing(database.get_connection()) as conn, conn:
        conn.executemany(
            "INSERT INTO clinicians VALUES (?, ?)",
            [(user, hash_password(password)) for user, password in (assigned, other)],
        )
        conn.executemany(
            "INSERT INTO patients VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ("P001", 32, 0, 1, 0, 0, assigned[0], "Low"),
                ("P002", 31, 0, 1, 0, 0, other[0], "Low"),
            ],
        )
        conn.execute("INSERT INTO patient_thresholds VALUES ('P001', 90)")


def send_and_check(url, assigned, other):
    complete = {
        "event_id": "DEMO-COMPLETE",
        "patient_id": "P001",
        "timestamp": (datetime.now(timezone.utc) - timedelta(minutes=6)).isoformat(),
        "heart_rate": 69,
        "spo2": 87,
        "systolic_bp": 115,
        "diastolic_bp": 66,
        "temperature": 36.3,
    }
    incomplete = dict(complete, event_id="DEMO-INCOMPLETE", spo2=85)
    del incomplete["heart_rate"]
    invalid = dict(complete, event_id="DEMO-INVALID", spo2=123)
    check(
        requests.post(feed.API_URL, json=complete, timeout=5).status_code == 401,
        "unauthenticated ingestion rejected",
    )
    for reading in (complete, incomplete, invalid):
        feed.queue_reading(reading)
    feed.retry_pending()
    feed.queue_reading(dict(incomplete, heart_rate=None))
    feed.retry_pending()
    check(feed.pending_count() == 0 and feed.review_count() == 1, "feed cleared confirmed events and kept one review item")

    def get(path, auth):
        response = requests.get(url + path, auth=auth, timeout=5)
        response.raise_for_status()
        return response.json()

    alerts = get("/clinician/alerts", assigned)["alerts"]
    check(
        [item["event_id"] for item in alerts] == ["DEMO-COMPLETE"]
        and alerts[0]["prediction"] == "Critical",
        "saved model produced one complete Critical alert",
    )
    events = get("/clinician/incomplete-events", assigned)["events"]
    check(
        len(events) == 1 and events[0]["event_id"] == "DEMO-INCOMPLETE"
        and events[0]["rule_alert_status"] == "open",
        "one incomplete event and rule alert after omitted-to-null retry",
    )
    issues = get("/clinician/data-quality", assigned)["issues"]
    check(
        len(issues) == 1 and issues[0]["event_id"] == "DEMO-INVALID"
        and issues[0]["reason"].endswith(": spo2"),
        "invalid SpO2 visible by field in the clinician review list",
    )
    check(
        get("/clinician/incomplete-events", other)["events"] == []
        and get("/clinician/alerts", other)["alerts"] == [],
        "other clinician cannot see the alerts",
    )


def check_dashboard(assigned):
    page = AppTest.from_file(str(ROOT / "dashboard" / "app.py")).run(timeout=30)
    page.text_input(key="login_id").set_value(assigned[0])
    page.text_input(key="login_password").set_value(assigned[1])
    next(item for item in page.button if item.label == "Sign in").click().run(timeout=30)
    check(not page.exception and not page.error, "dashboard signed in and loaded from the live local API")
    page.radio(key="clinician_view").set_value("Data quality").run(timeout=30)
    check(
        any("open rule-based SpO2 alert(s)" in item.value for item in page.warning),
        "dashboard showed the open incomplete SpO2 alert",
    )
    check(
        any(
            "receipt_delay_seconds" in item.value
            and (item.value["receipt_delay_seconds"] >= 360).any()
            for item in page.dataframe
        ),
        "dashboard displayed the delayed receipt",
    )
    button = next(item for item in page.button if item.label == "Acknowledge rule-based alert")
    button.click().run(timeout=30)
    check(
        not page.exception and not page.error
        and any("DEMO-INCOMPLETE was acknowledged" in item.value for item in page.success),
        "dashboard acknowledged the incomplete alert",
    )


def main():
    # The rehearsal never points to the operator's working databases.
    folder = ROOT / "data" / "private" / f"demo-{uuid4().hex}"
    folder.mkdir(parents=True)
    database.DATABASE_PATH = folder / "app.db"
    feed.QUEUE_FILE = folder / "feed.db"
    os.environ["SMART_VITALS_INGESTION_KEY"] = token_urlsafe(32)
    assigned = ("CL003", token_urlsafe(24))
    other = ("CL001", token_urlsafe(24))

    try:
        seed(assigned, other)
        with local_api() as url:
            feed.API_URL = url + "/readings"
            os.environ["SMART_VITALS_API_URL"] = url
            send_and_check(url, assigned, other)
            check_dashboard(assigned)
    finally:
        for database_file in folder.glob("*.db*"):
            database_file.unlink()
        folder.rmdir()


if __name__ == "__main__":
    main()
