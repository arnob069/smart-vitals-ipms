# Full pytest run — 10 November 2026

## Result

- Command: `python -m pytest -v`
- Environment: Windows, project `.venv`, Python 3.14.4, pytest 9.2.0.
- Result: **47 passed, 1 warning in 23.20 seconds**.

## Scope

The collected tests covered alert storage, password helpers, clinician
authentication and access, patient history, future-timestamp validation,
the feed queue, saved-model checks, patient-data consistency, project
foundation checks and reading identifier validation.

The four feed queue tests were included in this full run. Passing the
collected tests does not establish completion of all project requirements.

## Warning

The run reported a `StarletteDeprecationWarning`: the installed Starlette
test client usage of `httpx` is deprecated and the warning suggests `httpx2`.
The warning did not cause a test failure and remains to be reviewed.

## Remaining limitations

The feed has only had a short outage-and-recovery check. Conflict
reconciliation, retry limits and delayed-reading handling remain unfinished.

A clinician dashboard, notification delivery, alert acknowledgement,
configurable thresholds and broader end-to-end reliability checks also
remain unfinished. Complete application security and clinical validity have
not been established.

## AI assistance

Codex suggested the test command and drafted this record from the terminal
output I provided. I ran the tests and checked the displayed results.