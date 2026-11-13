# Alert acknowledgement tests — 13 November 2026

## Scope

These checks used synthetic patient data in the local Smart Vitals prototype.

An authenticated clinician can acknowledge an alert associated with an assigned patient. Acknowledgement changes the alert's status from `open` to `acknowledged`. It records that the alert was marked as seen; it does not record treatment or confirm external notification delivery.

## Automated acknowledgement tests

Command: `python -m pytest tests/test_alert_acknowledgement.py -q`

Result after implementation: **5 passed, 1 warning in 13.44 seconds**.

The tests used a temporary database and checked:

- Authentication is required.
- The assigned clinician can acknowledge an alert.
- The acknowledged status appears in the clinician's alerts and the patient's history.
- Another clinician cannot acknowledge the alert, and its status remains open.
- An unknown alert returns 404.
- Acknowledging the same alert twice leaves it acknowledged.

Before the API endpoint was implemented, the run reported **3 failed, 2 passed**. The two tests expecting 404 passed because the endpoint was missing, so they were not evidence that the ownership or unknown-alert checks worked at that stage. All five tests passed after implementation.

## Related regression tests

Command: `python -m pytest tests/test_clinician_alerts.py tests/test_patient_history.py tests/test_threshold_api.py tests/test_alert_reasons_api.py -q`

Result: **18 passed, 1 warning in 21.16 seconds**.

These tests exercised the existing clinician alerts, patient history, threshold API and alert-reason behaviour.

## Full test suite

Command: `python -m pytest -q`

Result: **73 passed, 1 warning in 40.27 seconds**.

The warning concerns Starlette TestClient's deprecated use of `httpx`. It remains unresolved and did not cause the tests to fail.

## Manual dashboard check

Signed in as CL003 and selected an open synthetic P001 threshold-test alert.

| Check | Observed result |
|---|---|
| Acknowledge the selected alert | A success message appeared. |
| Check the alert table | The selected alert changed to `acknowledged`; the other alert remained `open`. |
| Check P001's history | The same alert showed an acknowledged status. |
| Refresh the dashboard | The selected alert remained listed; the other alert remained open. |
| Check open-alert count | The count changed from 2 to 1. |

The acknowledgement changed the synthetic alert's status in the local project database.

## Screenshot evidence

- [Acknowledged P001 alert and remaining open alert](results/alert_acknowledgement_2026-11-13.png)

The screenshot shows the open-alert count of 1, the acknowledged alert, the remaining open alert and the acknowledged status in P001's history. It uses synthetic data.

## Limitations and further work

- This is a local prototype using synthetic data; it is not clinically validated.
- The dashboard check covered one successful acknowledgement. More dashboard error and usability checks are needed.
- The current implementation records the status, but does not record an acknowledgement timestamp or a separate acknowledgement audit trail.
- Patient-reassignment and historical-alert access policies remain unresolved.
- Acknowledgement does not demonstrate external notification delivery.
- The Starlette/httpx test warning remains unresolved.

## AI assistance

Codex inspected the existing alert code, suggested the acknowledgement tests, API and dashboard changes, guided the manual check, and drafted this record from the observed results.

I created and saved the test file, replaced and saved the API and dashboard code, ran the tests, operated the dashboard, acknowledged the synthetic alert, checked the displayed result and saved the screenshot.