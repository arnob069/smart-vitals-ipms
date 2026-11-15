# Live API and feed retry tests — 15 November 2026

## Scope

These checks used a synthetic P001 reading, a running local FastAPI server and the local feed queue. They tested how the API and feed handle an event submitted again after it has already been stored.

## Live API test

Event ID: `RETRY-LIVE-be4935238d1f496293fb0ee3c170924a`

| Request | Result | Observed response |
|---|---|---|
| Submit the new reading with SpO2 98 | Pass | HTTP 201; stored and classified Normal |
| Resubmit the identical reading | Pass | HTTP 200; response confirmed `already_stored: true` |
| Submit the same event ID with SpO2 changed to 97 | Pass | HTTP 409; a different reading with that event ID already existed |

An independent query of the local database found:

- **1 matching reading** for the event ID.
- The stored patient was P001, SpO2 remained **98.0**, and the prediction was **Normal**.
- **0 linked alerts** were found for this event.

The changed request did not overwrite the original stored reading in this API test.

## Live feed: identical retry

The local queue was checked first and contained **0 readings**. The stored synthetic event was placed in the queue and retried using:

`python -m simulator.live_feed --retry-only`

The feed reported:

- **1 queued reading** was retried.
- The event was **already stored and confirmed**, so it was removed from the queue.
- **0 readings** remained queued.

A subsequent database query found **1 matching reading** and **0 linked alerts** for the event.

## Live feed: conflicting retry

The same event ID was placed in the queue with SpO2 changed from 98 to 97. The feed was run again with `--retry-only`.

| Check | Observed result |
|---|---|
| Retry the conflicting event | HTTP 409; the feed kept it in the queue |
| Check queue after retry | 1 reading remained queued |
| Remove the deliberate test item by event ID and SpO2 value | 1 test item removed |
| Check queue after cleanup | 0 readings remained queued |

The cleanup removed the deliberate item from the feed queue. It did not delete the stored patient reading.

## Dashboard history check

In the dashboard, P001's history showed the `RETRY-LIVE` event with **SpO2 98** and prediction **Normal**. Its alert fields showed `None`.

Screenshot: [P001 live retry reading in dashboard history](results/live_retry_history_2026-11-15.png)

## Limitations

- These were local checks using one synthetic Normal reading and a deliberately changed copy.
- The events were placed in the queue after the original had been stored. This did not simulate an actual network response being lost.
- The earlier automated test simulated a lost response in code; see `docs/feed_retry_tests_2026-11-14.md`.
- A Normal prediction and no alert were observed for this reading; this is not evidence of clinical validity.
- The broader retry, security and reliability limitations in the earlier test record still apply.
- This is partial evidence for R2 and R9, not proof that either requirement is complete.

## AI assistance

Codex suggested the live test procedures, supplied the commands, reviewed the dashboard screenshot and drafted this record from the reported outputs.

I ran the local API and commands, checked the responses, queue and database output, removed the deliberate queue test item, checked the dashboard history, and saved the screenshot and this record.