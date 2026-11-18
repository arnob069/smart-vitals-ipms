# Ten-minute presentation and demonstration

| Time | What to show |
|---|---|
| 1 minute | Introduce MedLink's monitoring problem and the synthetic scope. |
| 2 minutes | Trace the feed, local API, model, SQLite and clinician dashboard using the [design diagram](../design-plan.md#architecture). Explain the model choice and local architecture. |
| 4 minutes | Show the feed and clinician dashboard. Show a stored complete-reading alert and assignment filtering. If prepared, show a separately stored incomplete event with an open demonstration SpO2 alert. Describe the controlled retry result and selected access checks using the [evidence matrix](../requirements-test-matrix.md). |
| 2 minutes | Present the [comparison](../results/model_comparison_2026-11-18.md), including 33 of 35 Critical-labelled readings caught and the two missed. Summarise the latest recorded suite and its environment caveat. |
| 1 minute | Explain limitations in alert delivery, security and handling missing or delayed data. |

## Rehearsal

From the repository root, run `python -m scripts.demo_check`. It opens a fresh synthetic database and runs the feed and dashboard against a local HTTP API. Look for the PASS lines for authentication, Critical classification, review, retries, access, receipt delay and acknowledgement. [Observed results](../demo-rehearsal-2026-11-18.md)

For the browser walkthrough, start the services with the [README](../../README.md#run-the-local-prototype). Sign in as the clinician assigned to P001 and save a demonstration SpO2 minimum of 90 for P001. In the keyed feed terminal, queue the same three synthetic cases used in the rehearsal. Each run generates new IDs.

```powershell
@"
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from simulator import live_feed

event = {
    "patient_id": "P001",
    "timestamp": (datetime.now(timezone.utc) - timedelta(minutes=6)).isoformat(),
    "heart_rate": 69, "spo2": 87, "systolic_bp": 115,
    "diastolic_bp": 66, "temperature": 36.3,
}
incomplete = dict(event, spo2=85)
del incomplete["heart_rate"]
live_feed.initialize_queue()
for label, reading in (
    ("COMPLETE", event), ("INCOMPLETE", incomplete), ("INVALID", dict(event, spo2=123))
):
    live_feed.queue_reading(dict(reading, event_id=f"DEMO-{label}-{uuid4()}"))
"@ | python -
python -m simulator.live_feed --retry-only
```

Refresh the dashboard and select P001. Match the complete and incomplete alerts to their separate headings. Show the delay column and the invalid SpO2 review reason, then acknowledge the incomplete alert. Use the automated rehearsal output to explain why a retry clears without duplicating the alert. Keep credentials out of screenshots.

## Explain the decisions

- The feed key authorises the sender. Clinician sign-in controls whose data appears in the dashboard.
- When required vital signs are missing, the model is skipped. A present, valid SpO2 value can still be compared with the configured demonstration threshold.
- The queue keeps a reading until the API confirms it. An identical retry can be cleared without creating another event or alert.
- A review item asks the operator to investigate a rejected submission. Acknowledging an alert marks it as seen. The prototype still has no external notifications or silent-sensor detection.
