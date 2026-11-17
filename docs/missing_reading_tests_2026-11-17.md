# Missing-reading tests — 17 November 2026

## Scope

These checks used synthetic patient data, a running local FastAPI server and the local feed queue. They examined how the prototype handles selected incomplete reading requests.

## Test 1: Missing heart rate

Patient: P001  
Event ID: `MISSING-HR-4528a28f41c8420aa078e37ea9a2d89f`

A reading was submitted without the `heart_rate` field.

| Check | Observed result |
|---|---|
| API response | HTTP 422; response identified `heart_rate` as required |
| Stored readings for the event | 0 |
| Linked alerts for the event | 0 |

The incomplete event was rejected and did not create a reading or alert in this test.

## Test 2: Missing glucose for a diabetic patient

Patient: P004, a synthetic patient with the diabetes flag  
Event ID: `MISSING-GLUCOSE-949a6e6884194a828ce301b18c1820d8`

A reading was submitted with glucose set to `null`.

| Check | Observed result |
|---|---|
| API response | HTTP 422; response stated that glucose is required for a diabetic patient |
| Stored readings for the event | 0 |
| Linked alerts for the event | 0 |

The incomplete event was rejected and did not create a reading or alert in this test.

## Test 3: Missing heart rate in the feed queue

Patient: P001  
Event ID: `MISSING-HR-QUEUE-20261117-001`

The queue was checked first and contained **0 readings**. One deliberate synthetic event without `heart_rate` was added to the queue and retried using `python -m simulator.live_feed --retry-only`.

| Check | Observed result |
|---|---|
| Feed retry | HTTP 422; event kept in the queue |
| Stored readings for the event | 0 |
| Linked alerts for the event | 0 |
| Matching queued items before cleanup | 1 |
| Deliberate test items removed | 1 |
| Readings still queued after cleanup | 0 |

The cleanup targeted the test event and checked that its queued payload had no `heart_rate` field. It removed the test item from the queue.

## Test 4: Missing heart rate with low synthetic SpO2

Patient: P001  
Event ID: `MISSING-HR-LOW-SPO2-0ff52efa558144f9b3264b4b09240d88`

A reading was submitted without `heart_rate` and with synthetic SpO2 set to 85. The value was selected for testing and is not clinical guidance.

| Check | Observed result |
|---|---|
| API response | HTTP 422; response identified `heart_rate` as required |
| Stored readings for the event | 0 |
| Linked alerts for the event | 0 |

The API rejected the incomplete event before it was stored. No alert was created for the SpO2 value in this event. This demonstrates a missing-data handling gap in the prototype.

## Limitations

- These are selected local checks using synthetic data, not a complete test of sensor dropout.
- Rejecting an incomplete reading avoids classifying it as a complete observation, but it also means that event is not assessed for deterioration.
- In Test 4, a low synthetic SpO2 value did not result in an alert because the event was rejected for a missing heart-rate field.
- The feed retains the rejected event. A policy for distinguishing permanently invalid events from events that should be retried, and for reviewing them, remains unfinished.
- The checks do not demonstrate that a clinician is notified about missing data or that the system detects a sensor that stops sending altogether.
- A missing glucose value for a non-diabetic patient is not applicable in this prototype and must not automatically be treated as a sensor fault.
- A missing-data reporting and follow-up policy still needs to be designed and tested.
- These checks provide partial evidence for R9; they do not establish that missing readings are handled without missed alerts.

## AI assistance

Codex suggested the test cases, supplied the commands and drafted this record from the reported outputs.

I ran the local API and commands, checked the responses, queue and database counts, removed the deliberate queue test item, and saved this record.