# Ten-minute presentation and demonstration

| Time | What to show |
|---|---|
| 1 minute | Introduce MedLink's monitoring problem and the synthetic scope. |
| 2 minutes | Trace the feed, local API, model, SQLite and clinician dashboard using the [design diagram](../design-plan.md#architecture). Explain the model choice and local architecture. |
| 4 minutes | Show the dashboard, P005’s saved threshold, and the complete and incomplete alert workflows. Use the [student’s 25 November captures](../results/manual-rehearsal-2026-11-25/README.md) as prepared evidence. Use the [evidence matrix](../requirements-test-matrix.md) for the separate retry and access checks. |
| 2 minutes | Present the [comparison](../results/model_comparison_2026-11-18.md), including 33 of 35 Critical-labelled readings caught and the two missed. Summarise the [automated regression run](../final-audit-verification.md) separately from the live walkthrough. |
| 1 minute | Explain limitations in alert delivery, security and handling missing or delayed data. |

## Rehearsal

From the repository root, run `python -m scripts.demo_check`. It opens a fresh synthetic database and runs the feed and dashboard against a local HTTP API. Look for the PASS lines for authentication, Critical classification, review, retries, access, receipt delay and acknowledgement. This script is a separate integration check. See the [final audit verification](../final-audit-verification.md) and the [earlier rehearsal](../demo-rehearsal-2026-11-18.md).

## P005 browser walkthrough

Use the [student’s 25 November laptop rehearsal](../results/manual-rehearsal-2026-11-25/README.md)
as the primary P005 evidence. The recorded complete event
`DEMO-P005-461082ff` was classified Critical at 88% SpO₂ against the
saved 90% minimum. The separately stored `INCOMPLETE-P005-f4c7cd77`
had no `heart_rate`, skipped full-model prediction and produced its own
SpO₂ rule alert. Both submissions returned HTTP 201 in the student’s
rehearsal notes and both alerts were acknowledged. The screenshots
also show four historical delay flags and the older P002 alert left open.
Use the event IDs printed by the live commands for a new walkthrough.

1. Start the API and dashboard using the [Windows setup](../../README.md#run-the-local-prototype). Use synthetic profiles and a local clinician account. In the standard profiles, P005 is assigned to CL001.
2. Sign in as the assigned clinician. Open **Patient details**, select **P005**, enter **90** in **Minimum SpO2 (%)**, and click **Save threshold**.
3. In the feed PowerShell window that inherited the ingestion key, send one complete synthetic P005 event. The command prints its event ID and status. If using an unactivated virtual environment, replace the final `python` with `.\.venv\Scripts\python.exe`.

```powershell
@"
import csv
import random
from simulator import live_feed

with live_feed.PATIENT_FILE.open(encoding="utf-8", newline="") as profiles:
    patient = next(row for row in csv.DictReader(profiles) if row["patient_id"] == "P005")
reading = live_feed.make_reading(patient, random.Random(42))
reading["spo2"] = 88
print(reading["event_id"], "HTTP", live_feed.send_reading(reading))
"@ | python -
```

4. When it returns **HTTP 201**, reselect P005 or reopen **Patient details**. Show **88%**, the saved **90%** threshold, the UTC measurement time and the stored model result.
5. Open **Alert centre**, find that event ID under **Complete-reading alerts**, show the recorded reason and click **Acknowledge alert** for the selected event. Explain that acknowledgement marks the alert as seen.
6. To demonstrate the separate incomplete path, rerun the feed block with `del reading["heart_rate"]` added immediately before `print(...)`. The block generates a new event ID and keeps the 88% SpO₂ value. After HTTP 201, find the new event in **Data quality** and show the missing heart rate. In **Alert centre**, select and acknowledge it under **Incomplete-event rule alerts**. Keep the historical P002 alert untouched if it is present.

## Extended data-quality walkthrough

Sign in as the clinician assigned to P001 and save a demonstration SpO2 minimum of 90 for P001. In the keyed feed terminal, queue the same three synthetic cases used in the rehearsal. Each run generates new IDs.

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

Open **Alert centre** to compare the complete alert with the separate incomplete-event rule alert. Open **Data quality** to show the delayed labels, the missing heart rate and the invalid SpO₂ review reason. Acknowledge the incomplete rule alert in either view. Use the rehearsal output to explain why an identical retry clears without duplicating the alert. Keep credentials out of screenshots.

## Explain the decisions

- The feed key authorises the sender. Clinician sign-in controls whose data appears in the dashboard.
- When required vital signs are missing, the model is skipped. A present, valid SpO2 value can still be compared with the configured demonstration threshold.
- The queue keeps a reading until the API confirms it. An identical retry can be cleared without creating another event or alert.
- A review item asks the operator to investigate a rejected submission. Acknowledging an alert marks it as seen. The prototype still has no external notifications or silent-sensor detection.
