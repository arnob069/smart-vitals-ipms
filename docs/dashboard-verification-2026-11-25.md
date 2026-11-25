# Dashboard verification, 25 November 2026

## Tested revision

The complete suite, integrated rehearsal and redesigned browser preview
ran from an archive of Git tree `7b6287a561ba66f1b2df86bd32821d536284d1a5`.
The comparison used a separate archive of the original `7822ded` commit.
Both browser instances connected to the same isolated local API and
synthetic database. The baseline and redesign were captured as CL001
before acknowledging the P005 alert.

The commit that introduces this record contains the exact tested
runtime and test files. The changes after testing add this record,
assessment links and screenshots. To identify the final commit, run
`git log --diff-filter=A --format=%H -- docs/dashboard-verification-2026-11-25.md`.
The tested Git object IDs below provide a reproducible check on the
dashboard, test and rehearsal contents in that commit.

| Path | Tested Git tree |
|---|---|
| `.streamlit/` | `de0a2df54250b49b1381624f085109ea9d0e83de` |
| `dashboard/` | `f6c110b0a35be764e0b508b0aeec3da5238af84e` |
| `scripts/` | `e1fed641596f935e2b765c3dd2391b17f7dd9819` |
| `tests/` | `48aacf99d46e78de22bef57dc895de46fbdd767e` |

## Automated verification

The full suite ran with Python 3.14.4 and Streamlit 1.67.0 on Windows.
The runner used `pytest -q -ra -p no:cacheprovider` and accessible
disposable folders in the Windows temporary directory. The workaround
was applied by the test runner. It required no project configuration
change. The archived checkout and temporary folders were removed
successfully.

| Passed | Failed | Skipped | Errors | Warnings | Execution time |
|---:|---:|---:|---:|---:|---:|
| 152 | 0 | 0 | 0 | 1 | 75.75 seconds |

The warning was Starlette TestClient's deprecated use of `httpx`. The
new Overview regression check confirmed one history request for the
selected patient on each selection. The earlier
[151-test record](missing-data-policy.md#9-evidence-and-test-results)
remains the evidence for the previous application revision.

The isolated `python -m scripts.demo_check` rehearsal passed all ten
existing checks. It verified rejection of unkeyed ingestion, queue
confirmation and review, complete Critical classification, the
incomplete omitted-to-null retry, the invalid SpO₂ field reason,
clinician isolation, dashboard sign-in, the open incomplete alert,
receipt delay, and acknowledgement of the incomplete alert. The
isolated checkout and both synthetic databases were removed.

## Browser verification

The Stage 4 checks used Chrome 157.0.8103.79 on Windows and two local
synthetic clinician accounts. The before-and-after captures use the
same 1536 × 1200 viewport and show five assigned patients and one open
complete alert for CL001 before acknowledgement. The redesigned view
also selects P005 in the trend panel. The narrow Overview was checked
at 420 × 900 after acknowledgement.

| Area | Observed result |
|---|---|
| Clinician access | The password was masked, an incorrect password was rejected, both accounts could sign in and sign out, and each roster contained only its assigned patients. Cross-assignment history, threshold and acknowledgement requests returned HTTP 404 in the checked cases. |
| Vitals and thresholds | All six chart choices rendered from stored measurements with units and a UTC time axis. P001's unavailable glucose was labelled unavailable. Saving P005's threshold left P001's threshold unchanged. |
| P005 complete alert | CL001 saved a 90% demonstration minimum and the simulator submitted `FINAL-P005-88` at 88%. The API returned HTTP 201 and classified the reading as Critical. The alert reason was `Model Critical and SpO2 below threshold`. The identical retry returned HTTP 200, leaving one reading and one alert. The browser acknowledgement was confirmed by the API. |
| Data quality and incomplete alert | The feed showed the rejected SpO₂ field, an accepted temperature of −50 appeared in review, and delayed and on-time Critical alerts had distinct arrival labels. The incomplete event showed the missing heart rate and a separate delayed SpO₂ rule alert. Acknowledgement of that rule alert was confirmed by the API. |
| Unavailable state | Temporarily moving the isolated feed queue caused HTTP 503. The dashboard reported that the feed review could not load. Restoring the queue returned the endpoint to HTTP 200. |
| Layout and navigation | The keyboard changed sidebar views. The narrow Overview had no horizontal page overflow. Wide record grids scroll independently. |

## Dated captures

All captures show the local educational prototype and synthetic fixtures.

- [Original dashboard at 7822ded](results/dashboard-redesign-2026-11-25/01-baseline-overview.png)
- [Redesigned Overview against the same synthetic data](results/dashboard-redesign-2026-11-25/02-redesigned-overview.png)
- [Sign-in](results/dashboard-redesign-2026-11-25/03-sign-in.png)
- [P005 latest vitals, trend and saved threshold](results/dashboard-redesign-2026-11-25/04-p005-patient-details.png)
- [Open P005 complete alert](results/dashboard-redesign-2026-11-25/05-p005-open-alert.png)
- [Acknowledged P005 complete alert](results/dashboard-redesign-2026-11-25/06-p005-acknowledged.png)
- [Data quality](results/dashboard-redesign-2026-11-25/07-data-quality.png)
- [Complete and incomplete alert panels](results/dashboard-redesign-2026-11-25/08-alert-centre.png)
- [Unavailable feed review](results/dashboard-redesign-2026-11-25/09-feed-unavailable.png)
- [Narrow Overview](results/dashboard-redesign-2026-11-25/10-narrow-overview.png)

The [missing-data policy](missing-data-policy.md) still records the
60-patient timing limitation. The Overview loads one patient's history
at a time because the roster endpoint returns profile information.
The checks used selected local synthetic cases. External alert delivery,
silent-sensor detection, production deployment and clinical validation
remain outside the demonstrated scope.

## Separate manual rehearsal

The student conducted a separate laptop rehearsal on application
revision `de15889` on 25 November. It exercised the P005 threshold
change and both acknowledgement paths as CL001, with the historical
P002 alert left open. The [manual rehearsal record and ten screenshots](results/manual-rehearsal-2026-11-25/README.md)
give the event IDs and final counters. This rehearsal adds browser
evidence and leaves the automated results above as recorded.
