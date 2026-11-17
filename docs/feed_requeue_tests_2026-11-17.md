# Feed review requeue tests — 17 November 2026

## Scope

These checks used synthetic data. A `--requeue` command was added to move a selected event from the local review list back to the pending queue without sending it immediately.

The command does not correct missing values. An unchanged invalid reading can receive HTTP 422 again and return to review.

## Automated tests

The related test run reported **26 passed, 1 warning in 9.75 seconds**.

The requeue tests used a temporary database and checked:

- A review item moves to pending with its payload preserved.
- An unknown event ID changes nothing.
- If the same event ID already exists in pending, the conflict is raised and both items are retained.

A separate storage-failure test checked that a failed insert into the review list leaves the original event and payload in pending.

The full suite reported **95 passed, 1 warning in 43.94 seconds**. The warning concerns Starlette TestClient's deprecated use of `httpx` and remains unresolved.

## Live local check

Event ID: `REQUEUE-LIVE-20261117-001`

The pending and review lists both contained zero items before the test. A synthetic P001 event with SpO2 85 and no heart-rate field was queued.

| Step | Observed result |
|---|---|
| Retry the incomplete event | HTTP 422; moved to review |
| Requeue the event | Moved to pending; command reported it had not been sent |
| Counts after requeue | 1 pending; 0 awaiting review |
| Query pending payload | Event was present with its original values and no heart-rate field |
| Retry the unchanged event | HTTP 422; moved back to review |
| Remove the deliberate test item | 1 item removed |
| Counts after cleanup | 0 pending; 0 awaiting review |

The SpO2 value was selected for synthetic testing and is not clinical guidance.

## Limitations and further work

- The command moves an item back to pending but does not correct its payload.
- A still-invalid event can return to review after another retry.
- The local review list does not notify a clinician or assess an incomplete reading for deterioration.
- The exact missing field is not yet recorded separately as the review reason.
- A complete correction, dismissal and audit workflow remains unfinished.
- These results provide partial evidence for R9 and do not prove that missing readings are handled without missed alerts.
- The unexplained disappearance of an earlier live review item remains recorded in `docs/feed_review_tests_2026-11-17.md`; this requeue test does not resolve it.
- The prototype uses synthetic data and is not clinically validated.

## AI assistance

Codex suggested the requeue design and tests, supplied the replacement code and live-check commands, and drafted this record from the reported outputs.

I updated and saved the code and tests, ran the automated and live checks, inspected the output, removed the deliberate test item, and saved this record.