# Manual dashboard rehearsal — 25 November 2026

The student started FastAPI and the redesigned Streamlit dashboard on the
laptop, signed in as **CL001**, and rehearsed the clinician workflow with
synthetic data on application revision `de15889`. The student recorded
startup and HTTP responses during the rehearsal. The screenshots show
the signed-in dashboard, stored events and acknowledgement messages.

## Results

- **P005 threshold** changed from **88% to 90%** and the dashboard
  confirmed the save. Both are demonstration values.
- **Complete event `DEMO-P005-461082ff`** was accepted with HTTP 201
  according to the rehearsal record. The dashboard showed **88% SpO₂**,
  a **Critical** Random Forest result, and the reason
  `Model Critical and SpO2 below threshold`. CL001 acknowledged the alert.
- **Incomplete event `INCOMPLETE-P005-f4c7cd77`** was accepted with
  HTTP 201 according to the rehearsal record. It had no `heart_rate`
  and skipped full-model prediction. Its **88% SpO₂** was below the
  **90%** demonstration threshold, which opened a separate rule-based
  alert. CL001 acknowledged that alert and the incomplete event remained stored.
- **Data quality** showed four historical delayed-reading flags for
  P002 and P003. The older open P002 alert was intentionally left
  untouched. The Normal result shown for P002 was its latest stored
  reading. The open alert belonged to an earlier reading.

| Final Overview metric | Count |
|---|---:|
| Assigned patients | 26 |
| Open complete alerts | 1 |
| Open incomplete alerts | 0 |
| Accepted reading flags | 4 |
| Feed review items | 0 |
| Stored incomplete events | 1 |

## Screenshot index

Original screenshots are listed in capture order. Times are from the
source filenames. Measurements displayed in the dashboard use UTC.

| Screenshot | Source time | What it shows |
|---|---|---|
| [01 · Overview before rehearsal](01-overview-before-rehearsal.png) | 16:55:48 | Starting Overview cards with 26 assigned patients, one open complete alert and four accepted-reading flags. |
| [02 · P002 patient details](02-p002-patient-details-normal.png) | 16:58:15 | P002's profile, latest Normal result, vital-sign cards and heart-rate chart. |
| [03 · P005 threshold at 88%](03-p005-patient-details-threshold-88.png) | 16:59:13 | CL001 viewing P005's profile and existing 88% demonstration minimum before the change. |
| [04 · P005 threshold saved at 90%](04-p005-threshold-saved-90.png) | 17:00:40 | The 90% minimum and save confirmation. The vitals shown are from an earlier reading. |
| [05 · Open P005 complete alert](05-p005-complete-critical-alert-open.png) | 17:04:30 | The selected rehearsal event, its 88% SpO₂, Critical result and combined alert reason. |
| [06 · P005 complete alert acknowledged](06-p005-complete-alert-acknowledged.png) | 17:06:18 | Confirmation for the complete event and the older P002 alert still open. |
| [07 · Historical delayed readings](07-data-quality-historical-delayed-readings.png) | 17:08:25 | Four delayed accepted readings and an empty feed review list. |
| [08 · Open P005 incomplete rule alert](08-p005-incomplete-rule-alert-open.png) | 17:13:16 | The stored incomplete event, missing heart rate and open SpO₂ rule alert. |
| [09 · P005 incomplete rule alert acknowledged](09-p005-incomplete-rule-alert-acknowledged.png) | 17:14:36 | The rule-alert confirmation, acknowledged status and retained incomplete event. |
| [10 · Final Overview](10-overview-final-counters.png) | 17:15:54 | All six final counts and P002 as the remaining open complete alert. |

The automated suite was not rerun for the manual rehearsal. The
[Stage 4 verification record](../../dashboard-verification-2026-11-25.md#automated-verification)
contains the earlier result of **152 passed, zero failures, zero skips
and one existing deprecation warning**. This rehearsal provides
evidence for a local educational prototype using synthetic data.
