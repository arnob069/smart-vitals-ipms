# Feed review-reason tests — 17 November 2026

## Scope

The feed was updated to provide a clearer reason for selected HTTP 422 responses. It recognises missing required fields and the API message for missing glucose for a diabetic patient. Unrecognised or unreadable responses use a generic reason.

The reason is stored separately from the event payload. The code does not copy the full API response into the reason.

## Automated tests

Command: `python -m pytest tests/test_feed_review_reason.py tests/test_feed_review.py tests/test_live_feed_queue.py tests/test_feed_lost_response.py tests/test_reading_retry.py -q`

Result: **30 passed, 1 warning in 8.74 seconds**.

The new reason tests checked:

- A missing heart-rate response identifies `heart_rate`.
- The selected diabetic-glucose response identifies glucose.
- An unreadable response uses the generic reason.
- An unrecognised response format uses the generic reason.
- The test reading value is not copied into the missing-heart-rate reason.

The full suite reported **99 passed, 1 warning in 42.46 seconds**. The warning concerns Starlette TestClient's deprecated use of `httpx` and remains unresolved.

## Live local check

Event ID: `REASON-LIVE-20261117-001`

The pending and review lists were empty before the test. A synthetic P001 reading without heart rate and with SpO2 85 was queued and sent to the local API.

| Check | Observed result |
|---|---|
| Feed response | HTTP 422; event moved to review |
| Review reason | `HTTP 422: missing required field(s): heart_rate` |
| Review payload | Original synthetic event displayed |
| Targeted cleanup | 1 deliberate test item removed |
| Counts after cleanup | 0 pending; 0 awaiting review |

The SpO2 value was used for synthetic testing and is not clinical guidance.

## Limitations

- The live check covered a missing heart-rate field. The diabetic-glucose reason was tested automatically, not demonstrated live in this check.
- Other validation errors can still receive a generic review reason.
- The review list is local to the feed and does not notify a clinician.
- An incomplete reading is not classified, and this feature does not establish that deterioration alerts cannot be missed.
- The earlier unexplained disappearance of a live review item remains documented in `docs/feed_review_tests_2026-11-17.md`.
- These checks provide partial evidence for R9, not proof that the requirement is complete.
- The prototype uses synthetic data and is not clinically validated.

## AI assistance

Codex suggested the reason-handling approach and tests, supplied the replacement feed code and live-check commands, and drafted this record from the reported results.

I saved the code and tests, ran the automated tests and live commands, checked the output, removed the deliberate test item and saved this record.