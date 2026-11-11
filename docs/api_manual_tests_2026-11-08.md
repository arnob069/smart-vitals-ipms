# Manual API tests — 8–9 November 2026

All patient profiles and readings used in these tests were synthetic.

## Prediction endpoint — 8 November

Method: FastAPI Swagger UI at http://127.0.0.1:8000/docs.  
Model: `models/first_model.joblib`.

| Test | Expected | Observed | Outcome |
|---|---|---|---|
| Normal example, CSV line 2 | 200, Normal | 200, Normal | Pass |
| Critical example, CSV line 3 | 200, Critical | 200, Critical | Pass |
| Warning example, CSV line 94 | 200, Warning | 200, Warning | Pass |
| risk_group set to Unknown | 422, invalid risk group | 422, expected message | Pass |
| spo2 set to 101 with valid risk group | 422, invalid spo2 | 422, maximum 100 reported | Pass |

These checks demonstrate prediction API integration for three selected
examples and rejection of two invalid inputs. They do not measure
generalisation, clinical validity, or completion of all system requirements.

The examples came from `ml_readings.csv`; their training/test membership
was not checked during these manual tests.

Evidence: `predict_warning_2026-11-08.png`.

## Reading storage and duplicate handling — 8 November

Method: submitted a synthetic reading to `POST /readings` and checked the
SQLite database independently.

| Test | Expected | Observed | Outcome |
|---|---|---|---|
| Submit valid event `API-TEST-20261108-001` for P001 | 201, prediction returned and reading stored | 201, Normal, `stored: true`; reading independently found in SQLite | Pass |
| Resubmit the same event | 409 and no additional copy | 409; database count confirmed exactly one copy | Pass |

The stored event had measurement timestamp `2026-11-08T03:00:00+00:00`
and receipt timestamp `2026-11-08T02:36:58.913064+00:00`.

## Persistence check — 9 November

Method: stopped FastAPI with Ctrl+C, restarted it, and queried SQLite from a
separate terminal after application startup completed.

| Test | Expected | Observed | Outcome |
|---|---|---|---|
| Find the previously stored event after a server restart | Exactly one matching reading remains | One matching row with the expected event ID, patient ID, timestamp and Normal prediction | Pass |

The returned row was:

| Event ID | Patient ID | Measurement timestamp | Prediction |
|---|---|---|---|
| API-TEST-20261108-001 | P001 | 2026-11-08T03:00:00+00:00 | Normal |

This is partial evidence for R6: persistence of one reading was checked.
Reading-history retrieval, alert storage and alert-history retrieval remain
to be implemented or verified.

## Future timestamp policy and tests — 9 November

The prototype allows a measurement timestamp up to five minutes ahead of
the server's receipt time, to allow for differences between clocks. A
timestamp more than five minutes ahead is rejected with HTTP 422 before
classification or storage. Five minutes is a project assumption, not a
clinical standard.

Method: sent synthetic readings to `POST /readings` using Swagger UI or a
command-line request, then queried SQLite independently.

| Test | Expected | Observed | Outcome |
|---|---|---|---|
| Timestamp far in the future: `FUTURE-TEST-001` | 422; no stored row | 422 with future-timestamp message; zero matching rows | Pass |
| Timestamp generated two minutes ahead: `FUTURE-WITHIN-001` | 201; reading stored | 201, Normal, `stored: true`; matching row found | Pass |
| Timestamp generated six minutes ahead: `FUTURE-BEYOND-001` | 422; no stored row | 422 with future-timestamp message; zero matching rows | Pass |

For the accepted reading, the database recorded:

- Measurement timestamp: `2026-11-09T12:09:46.353303+00:00`
- Receipt timestamp: `2026-11-09T12:07:46.475882+00:00`

The measurement time was approximately 1 minute 59.9 seconds ahead of
receipt, within the five-minute allowance.

The original stored event `API-TEST-20261108-001` remains in the database.
It was accepted before the future-timestamp policy was added.

### Remaining R9 work

The tests above do not verify the exact five-minute boundary. Policies and
tests for delayed and missing readings, other anomalies, outages, and alert
behaviour remain outstanding. The duplicate check does not establish
complete alert deduplication. R9 remains unfinished.

## AI assistance

On 8 November, ChatGPT helped translate existing CSV rows into API requests,
suggested validation checks, and drafted the original prediction-test record.
I executed the tests and checked the responses in Swagger UI.

On 9 November, Codex helped guide the server restart and database checks,
suggested the future-timestamp validation code and test commands, and
drafted this updated record from my reported results. I chose the
five-minute prototype allowance, entered the code, ran the tests and checked
the displayed results.