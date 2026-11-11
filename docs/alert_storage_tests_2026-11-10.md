# Alert storage tests — 10 November 2026

## Scope

All readings and patient profiles used were synthetic. These checks cover alert creation and storage, not clinician access, alert display or delivery.

## Automated storage tests

Command: `python -m pytest tests/test_alert_storage.py -v`

Result: **5 passed in 0.59 seconds**. The tests used a temporary SQLite database.

- A Critical reading created an open alert linked to its reading and assigned to clinician CL003.
- Normal and Warning readings did not create alerts.
- A duplicate event did not create a second reading or alert.
- A simulated alert insertion failure rolled back the reading as well.

These tests exercise storage functions, not the complete live HTTP flow.

## Live API and database checks

Method: submitted a synthetic P001 reading to `POST /readings` using Swagger UI, then queried SQLite from a separate terminal.

| Check | Observed | Result |
|---|---|---|
| Submit `ALERT-TEST-20261110-001` | HTTP 201, Critical, `stored: true` | Pass |
| Inspect linked alert and reading | Open alert assigned to CL003, linked to P001, measurement timestamp and submitted vital signs | Pass |
| Resubmit the same event | HTTP 409; database counts remained one reading and one alert | Pass |

The stored measurement timestamp was `2026-11-01T08:01:00+00:00`; the alert creation time was `2026-11-10T00:49:28.204890+00:00`. This was a deliberately old synthetic reading. A policy for delayed readings remains unfinished.

The first attempt used `2026-11-10T10:00:00+00:00`, which was more than five minutes ahead of server time; it returned 422 as designed. The request was then corrected to the earlier timestamp before the successful test.

The example was selected from the existing synthetic CSV. Its membership in model training or test data was not checked for this integration test. It does not measure generalisation or clinical validity.

## Limitations

Alert creation is partial evidence for R4 and R6. The current checks do not show that a clinician can view or receive an alert, that access is restricted to assigned patients, or that alert history and acknowledgement are available. Delayed-reading handling and broader R9 reliability remain unfinished. Normal and Warning cases were checked in temporary-database tests, not in this live API check.

## AI assistance

Codex reviewed the existing design, suggested the alert table, storage code, automated tests and manual checks, and drafted this record from the reported output. It supplied the initial future-dated test timestamp in error; I observed the 422 response and ran the corrected request. I entered the code, executed the tests and database queries, and checked the displayed results.
