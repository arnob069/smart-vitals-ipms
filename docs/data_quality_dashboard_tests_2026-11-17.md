# Data-quality dashboard tests — 17 November 2026

## Scope

These checks used synthetic data. A protected clinician API endpoint and dashboard section were added to show selected feed review items for currently assigned patients.

The section displays data-quality issues separately from model alerts. The dashboard wording was later adjusted to say that some listed readings may not have been assessed by the model, rather than making that claim for every possible HTTP 422 response.

## Automated API tests

The related API and clinician test run reported **17 passed, 1 warning in 29.17 seconds**.

The new endpoint tests used temporary application and queue databases and checked:

- Authentication is required.
- CL003 receives the issue for assigned patient P001.
- CL001 receives the issue for assigned patient P002.
- A missing review database returns HTTP 503 instead of an empty list.

These are selected API checks, not a complete security assessment.

## Automated dashboard error check

Command: `python -m pytest tests/test_dashboard_data_quality.py -q`

The first run timed out while starting Streamlit's test environment after its default three-second timeout. The test was updated to allow more startup time.

The next run reported **1 passed in 5.93 seconds**. Using a simulated HTTP 503 response, it checked that the dashboard displayed an error and did not display the message saying no data-quality issues were listed.

This did not test recovery from a real database failure.

## Full test suite

The latest run of `python -m pytest -q` reported **104 passed, 1 warning in 48.76 seconds**.

The warning concerns Starlette TestClient's deprecated use of `httpx` and remains unresolved.

## Live dashboard check

Event ID: `QUALITY-DASH-20261117-001`

A synthetic P001 reading was queued without heart rate and with SpO2 85. The value was chosen for testing and is not clinical guidance.

| Check | Observed result |
|---|---|
| CL003 dashboard | One P001 data-quality issue was displayed with the missing `heart_rate` reason |
| Separation from alerts | The issue appeared in the data-quality section, separate from model alerts |
| CL001 dashboard | The P001 issue was not displayed; the section said no issues were currently listed for CL001's assigned patients |
| Cleanup | The deliberate review item was removed; 0 pending and 0 review items remained |
| Updated wording | The dashboard displayed that some readings may not have been assessed by the model |

The CL003 and CL001 screenshots below were captured before the wording update. For this particular missing-heart-rate event, the API rejected the request before model assessment.

## Screenshot evidence

- [CL003 view showing the P001 data-quality issue](results/data_quality_cl003_2026-11-17.png)
- [CL001 view without the P001 issue](results/data_quality_cl001_2026-11-17.png)

## Limitations and further work

- These are selected local checks, not a complete security or patient-reassignment assessment.
- The review list is in the feed's local queue database. The API's missing-database response and the dashboard's response to a simulated 503 were tested separately; a real failure and recovery were not demonstrated end to end.
- The dashboard shows issues for currently assigned patients. Events without a usable assigned patient require a separate operator workflow.
- The issue is not an automated external notification. Some rejected readings may not have been assessed by the model.
- A data-quality warning does not establish that the system catches all deterioration or prevents missed alerts.
- Correcting, resolving and auditing review items remains unfinished.
- The unexplained disappearance of an earlier review item remains documented in `docs/feed_review_tests_2026-11-17.md`.
- These checks provide partial evidence for R5 and R9; they do not establish that either requirement is complete.
- The prototype uses synthetic data and is not clinically validated.

## AI assistance

Codex suggested the endpoint, dashboard changes and tests, supplied replacement code and live-check commands, reviewed the screenshots, and drafted this record from the reported results.

I created and saved the test files, replaced and saved the API and dashboard code, ran the tests and live checks, signed in as the demonstration clinicians, saved the screenshots, removed the deliberate review item and saved this record.