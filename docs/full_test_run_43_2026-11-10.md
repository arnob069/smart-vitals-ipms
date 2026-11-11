# Full pytest run — 10 November 2026

## Result

- Command: `python -m pytest -v`
- Environment: Windows, project `.venv`, Python 3.14.4, pytest 9.2.0.
- Result: **43 passed, 1 warning in 23.37 seconds**.

## Scope

The collected tests covered alert storage, password helpers and clinician
authentication, clinician patient and alert access, future-timestamp
validation, saved-model checks, patient-data consistency, patient history,
project foundation checks and reading identifier validation.

Passing these tests confirms the specific behaviours they exercise. It does
not demonstrate that all 11 requirements or all assessment outputs are
complete.

## Warning

The run reported a `StarletteDeprecationWarning`: the installed Starlette
test client usage of `httpx` is deprecated and the warning suggests `httpx2`.
The warning did not cause a test failure. It remains to be reviewed.

## Remaining limitations

Continuous ingestion, a clinician dashboard, notification delivery,
alert acknowledgement, configurable thresholds and broader reliability
handling remain unfinished or require end-to-end verification.

Clinician-specific patient, alert and history endpoints have been tested,
but complete application security has not been established. The policy for
historical alerts after patient reassignment remains unresolved. The model
and system use synthetic data and have not been clinically validated.

## AI assistance

Codex suggested the test command and drafted this record from the terminal
output I provided. I ran the tests and checked the displayed results.