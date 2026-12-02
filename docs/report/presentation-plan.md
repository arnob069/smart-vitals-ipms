# Ten-minute presentation and demonstration

| Time | What to show |
|---|---|
| 1 minute | Introduce MedLink's monitoring problem and the synthetic scope. |
| 2 minutes | Trace the feed, local API, model, SQLite and clinician dashboard using the [design diagram](../design-plan.md#architecture). Explain the model choice and local architecture. |
| 4 minutes | Show the dashboard, P005’s saved threshold, and the complete and incomplete alert workflows. Use the [student’s 25 November captures](../results/manual-rehearsal-2026-11-25/README.md) as prepared evidence. Use the [evidence matrix](../requirements-test-matrix.md) for the separate retry and access checks. |
| 2 minutes | Present the [comparison](../results/model_comparison_2026-11-18.md), including 33 of 35 Critical-labelled readings caught and the two missed. Summarise the [automated regression run](../final-audit-verification.md) separately from the live walkthrough. |
| 1 minute | Explain limitations in alert delivery, security and handling missing or delayed data. |

## ASUS laptop setup

Open the migrated project in VS Code and select PowerShell in the integrated terminal.

```powershell
Set-Location -LiteralPath "$env:USERPROFILE\Projects\smart-vitals-ipms"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\WIN-Start.ps1
```

Check [FastAPI health](http://127.0.0.1:8000/health) and open the [dashboard](http://127.0.0.1:8501). The launcher also runs the default simulator batch of six readings across three synthetic patients. The local `WINDOWS-REHEARSAL.md` and the Presentation Kit’s `DEMO-COMMANDS.txt` document the launcher, logs and shutdown. For a fresh checkout, use the [repository setup](../../README.md#run-the-local-prototype).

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

1. Sign in privately as **CL001**. Open **Patient details**, select **P005** and confirm the saved **90%** minimum SpO₂.
2. At the complete-reading cue, run the following command in the same integrated PowerShell terminal. Confirm **HTTP 201** and note the new event ID.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\WIN-DemoReading.ps1 -Mode Critical
   ```

3. Reselect P005 or reopen **Patient details** if needed. Show the **88%** SpO₂ reading, **90%** threshold, UTC measurement time and stored model result. In **Alert centre** under **Complete-reading alerts**, select the matching event, show the reason and click **Acknowledge alert**.
4. At the incomplete-reading cue, run the following command. Confirm **HTTP 201** and note its new event ID.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\WIN-DemoReading.ps1 -Mode Incomplete
   ```

5. In **Data quality**, show the missing heart rate and the **88%** SpO₂. In **Alert centre** under **Incomplete-event rule alerts**, select and acknowledge the matching event. Leave the historical P002 alert open if it is present.

## Recorded integration check

The [final audit verification](../final-audit-verification.md) records `python -m scripts.demo_check` as a separate integration check using fresh synthetic databases and a local HTTP API. The [18 November rehearsal](../demo-rehearsal-2026-11-18.md) provides historical context.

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
