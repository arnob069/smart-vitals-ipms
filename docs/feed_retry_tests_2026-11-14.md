# Feed retry tests — 14 November 2026

## Scope

These checks used synthetic readings and temporary databases. They examined what happens when the API stores a reading but the feed does not receive the first response.

The retry behaviour is designed to distinguish an identical reading from a different reading using the same event ID:

- A newly stored reading receives HTTP 201.
- An identical retry receives HTTP 200 with an `already_stored` confirmation.
- A different reading with the same event ID receives HTTP 409.
- The feed removes a confirmed identical retry from its queue. It retains conflicts and unconfirmed responses.

## Lost-response simulation

`tests/test_feed_lost_response.py` simulates the API storing a Critical reading and the first response being lost. The test then retries the event.

The final test checks that:

1. The first API request returns 201, but the feed sees a simulated connection error and keeps the event queued.
2. The retry receives an HTTP 200 confirmation, and the event is removed from the queue.
3. The temporary database contains one reading and one linked alert for that event.

The prediction is fixed as Critical in this test so it can focus on storage, alert creation and retry behaviour. The connection loss is simulated in code; this is not a real network outage test.

Before this change, a separate run of the test recorded the previous behaviour: the retry received 409, and the event remained in the queue. The test was then updated to check the new behaviour.

## API retry checks

Command: `python -m pytest tests/test_reading_retry.py -q`

Result after expanding the checks: **9 passed, 1 warning in 6.41 seconds**.

The checks cover:

- Confirmation of an identical retry without a second reading or alert.
- Rejection of a different patient, measurement timestamp, heart rate, SpO2, systolic blood pressure, diastolic blood pressure or temperature under the same event ID.
- Confirmation when the same measurement time is expressed using a different timezone offset.

The tests use a fixed Critical prediction and temporary database. They do not establish clinical model performance.

## Queue and combined checks

Command: `python -m pytest tests/test_reading_retry.py tests/test_live_feed_queue.py tests/test_feed_lost_response.py -q`

Result before the API retry tests were expanded: **12 passed, 1 warning in 5.41 seconds**.

The queue tests include a confirmed retry, a conflict, connection failure, unreadable response and selected cases where a response does not provide the expected confirmation.

## Full test suite

Command: `python -m pytest -q`

Latest result after expanding the retry tests: **88 passed, 1 warning in 39.10 seconds**.

The warning concerns Starlette TestClient's deprecated use of `httpx`. It remains unresolved and did not cause the tests to fail.

## Limitations and further work

- The lost response was simulated; the new retry behaviour has not yet been demonstrated with a real network interruption.
- The tests cover selected differences in readings. Glucose retry cases and changes to patient profiles require further checks.
- The implementation checks patient details and runs classification before handling a duplicate. Changes to patient details or model availability could affect a later retry; this requires further evaluation.
- Broader retry limits, queue monitoring, delayed-reading policy and long-term reliability remain unfinished.
- The `/readings` endpoint remains unprotected. This local synthetic-data prototype is not suitable for real patient data.
- These results provide partial evidence for R2 and R9; they do not demonstrate completion of either requirement.

## AI assistance

Codex inspected the feed and API, suggested the retry approach and tests, supplied replacement code, helped identify that the earlier feed version was still saved after a test failure, and drafted this record from the reported results.

I created and saved the test files, replaced and saved the API and feed code, ran the tests, reported the results and checked the output.