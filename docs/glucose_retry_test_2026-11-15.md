# Glucose retry test — 15 November 2026

## Scope

This live local API check used P004, a synthetic patient with the diabetes flag. It tested whether a changed glucose value is treated as a conflict when the same event ID is reused.

## Method and results

Event ID: `GLUCOSE-RETRY-252cf718c7d5484da7945cb7bee29b71`

| Request | Observed result |
|---|---|
| Submit a new reading with glucose 120 mg/dL | HTTP 201; stored and classified Normal |
| Resubmit the identical reading | HTTP 200; response confirmed `already_stored: true` |
| Submit the same event ID with glucose changed to 121 mg/dL | HTTP 409; a different reading with that event ID already existed |

An independent query of the local database found:

- **1 matching reading** for the event ID.
- The stored patient was P004.
- Glucose remained **120.0 mg/dL** and the prediction was **Normal**.
- There were **0 linked alerts** for this event.

The changed-glucose request did not overwrite the original reading in this test case.

## Dashboard history check

P004's dashboard history showed the `GLUCOSE-RETRY` reading with glucose **120**, prediction **Normal**, and no linked alert.

Screenshot: [P004 glucose retry reading in dashboard history](results/glucose_retry_history_2026-11-15.png)

## Limitations

- This was one live local API test using synthetic data.
- It did not test the feed queue or simulate a lost network response.
- The Normal prediction and absence of an alert do not demonstrate clinical validity.
- Patient-profile changes, broader retry policies and other reliability cases remain to be evaluated.
- This provides partial evidence for R2 and R9, not proof that either requirement is complete.

## AI assistance

Codex suggested the test, supplied the commands, reviewed the dashboard screenshot and drafted this record from the reported results.

I ran the commands, checked the API and database output, checked the dashboard history, and saved the screenshot and this record.