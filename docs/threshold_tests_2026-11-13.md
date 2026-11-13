# SpO2 threshold checks — 13 November 2026

## Scope

These checks used synthetic patient data in the local Smart Vitals
prototype. The threshold values were chosen for testing and are not
clinical guidance.

The first threshold implementation supports a per-patient SpO2 minimum.
A new reading below the saved minimum creates an alert. A model prediction
of Critical also creates an alert, whether or not the threshold is crossed.
If both conditions apply, one linked alert is created.

## Automated checks

| Check | Result |
|---|---|
| Save a valid patient threshold | Passed |
| Reject out-of-range thresholds and an unknown patient | Passed |
| Require authentication for threshold access | Passed |
| Restrict threshold access to the assigned clinician | Passed |
| Update one patient's threshold without changing another's | Passed |
| Create an alert for a reading below the threshold | Passed |
| Do not create a threshold alert at or above the minimum | Passed |
| Preserve model Critical alerts | Passed |
| Create one alert when both conditions apply | Passed |
| Retain the threshold used when an alert was created | Passed |
| Return alert reasons in the clinician alerts and history endpoints | Passed |

The full automated suite reported **68 passed, 1 warning** in 31.77 seconds.
The warning concerns deprecated httpx use in Starlette's TestClient. It
remains unresolved.

## Manual dashboard and live checks

- CL003 selected P001 and saved an SpO2 test minimum of 90%.
- After refreshing, the dashboard displayed P001's saved minimum as 90%.
- P004 displayed no configured SpO2 minimum.
- A new synthetic P001 reading with SpO2 89 was submitted to the local API.
  The API returned HTTP 201 and classified the reading as Critical.
- The dashboard displayed an open alert for the test event, with
  `spo2_min_at_alert` of 90 and the reason
  `Model Critical and SpO2 below threshold`.
- The saved local record was also checked for patient P001, SpO2 89,
  Critical prediction, open alert status and threshold 90.

## Screenshot evidence

- [P001 threshold and combined alert](results/threshold_p001_live_test_2026-11-13.png)

## Limitations

The live test triggered both the model and the threshold. A threshold-only
alert was tested automatically but has not yet been demonstrated through
the live dashboard.

Only an SpO2 minimum is configurable in this version. The full R10
requirement is not marked complete. There is no dashboard control to remove
a threshold. Dashboard error handling and threshold changes require further
manual testing. Threshold settings and model results are not clinically
validated.

The alert is stored and displayed in the local prototype. External
notification delivery and alert acknowledgement remain unfinished.

## AI assistance

Codex suggested the implementation and tests, inspected the project files
and test results, checked the saved synthetic alert record, and drafted
this document. I entered and saved the code, ran the tests, operated the
dashboard, submitted the synthetic reading and saved the screenshot.