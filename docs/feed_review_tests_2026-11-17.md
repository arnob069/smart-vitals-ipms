# Feed review-list tests — 17 November 2026

## Scope

These checks used synthetic data. The feed was changed to move events receiving HTTP 422 from the pending queue to a separate local review list, retaining the event payload.

The review list is intended for a feed operator. It does not notify a clinician or assess an incomplete reading for deterioration.

## Automated tests

The related test run reported **22 passed, 1 warning in 14.97 seconds**.

The new review-list tests used a temporary database and checked that an event receiving HTTP 422:

- Moves from pending to review with its payload preserved.
- Is not retried again as a pending item.
- Remains in the review list when the queue is initialized again.

The full suite subsequently reported **91 passed, 1 warning in 43.77 seconds**. The warning concerns Starlette TestClient's deprecated use of `httpx` and remains unresolved.

## First live local check

Event ID: `REVIEW-LIVE-20261117-001`

The pending and review lists both showed zero items before the test. A synthetic P001 reading with SpO2 85 and no heart-rate field was added to the pending queue.

| Check | Observed result |
|---|---|
| Retry the queued event | HTTP 422; the feed reported that it moved the event to review |
| Counts after retry | 0 pending; 1 awaiting review |
| Display review list | The event ID, HTTP 422 reason and original payload were displayed |
| Retry pending again | 0 events retried; 1 still awaiting review |
| Check main database | 0 stored readings and 0 linked alerts for the event |

The SpO2 value was selected for synthetic testing and is not clinical guidance.

## First cleanup discrepancy

A targeted cleanup command reported **0 test items removed**, while the subsequent counts showed **0 pending and 0 awaiting review**. A read-only query against the displayed queue-file path found the test event in neither table.

The event had appeared in the review list earlier, but the available outputs do not establish how it disappeared. The cleanup was therefore not confirmed as the cause.

## Controlled recheck

Event ID: `REVIEW-RECHECK-20261117-002`

A second synthetic P001 event with SpO2 85 and no heart-rate field was queued and retried.

| Check | Observed result |
|---|---|
| Retry the queued event | HTTP 422; the feed moved it to review |
| Counts after retry | 0 pending; 1 awaiting review |
| Display review list | The event ID, reason and payload were displayed |
| Query the queue in a separate command | No pending match; the event and payload were present in review |
| Targeted cleanup | 1 test item removed |
| Counts after cleanup | 0 pending; 0 awaiting review |

The recheck showed that the second item persisted across separate commands and could be removed explicitly. It did not establish what happened to the first item.

## Limitations and further work

- The review list is local to the feed and does not notify a clinician.
- The incomplete event is not classified, and no alert was created for its synthetic SpO2 value.
- HTTP 422 is recorded as a general reason; the exact missing field is not yet recorded separately.
- There is no implemented dashboard control or documented resolution workflow for review items.
- The disappearance of the first live test item remains unexplained.
- This is partial evidence for R9, not proof that missing readings are handled without missed alerts.
- These checks used synthetic data and do not establish clinical validity.

## AI assistance

Codex suggested the review-list design and tests, supplied the feed code and live-check commands, and drafted this record from the reported outputs.

I created and saved the test file, replaced and saved the feed code, ran the tests and live commands, checked the displayed results and removed the second deliberate test item.