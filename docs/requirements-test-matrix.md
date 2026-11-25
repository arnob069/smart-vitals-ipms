# Requirements-to-evidence matrix

**Working evidence snapshot: 25 November 2026.**

The official assessment brief is authoritative. This matrix records the current prototype and selected evidence. A requirement marked **partial** has some implementation or test evidence, but the whole requirement has not been demonstrated.

All tests described here use synthetic data. Passing individual tests does not establish clinical safety or complete compliance. Earlier test records describe the system at the time of those tests; later records may supersede some of their limitations.

## Requirements

| ID | Requirement | Implementation and evidence | Assessment and remaining work |
|---|---|---|---|
| R1 | Group patients by conditions and history | `simulator/generate_patients.py` assigns Low, Medium or High risk using an educational score. The inspected profile CSV contains 60 synthetic patients across all three groups. See `data/DATA_CARD.md`. | **Implemented; partial evidence.** Confirm stored and displayed groups against assignments. Document the score's assumptions and limitations. |
| R2 | Continuously ingest a simulated feed | `simulator/live_feed.py` sends synthetic readings and uses a persistent queue. `docs/live_feed_test_2026-11-10.md` records six accepted events across three patients and two rounds. `docs/feed_recovery_test_2026-11-10.md` records six queued events recovered after a short outage. Later retry records document selected duplicate and conflict checks. On 18 November, one manually queued incomplete event reached the API and dashboard through an isolated feed, and an identical queued retry cleared without a duplicate event or alert. See [Missing-data policy](missing-data-policy.md#7-feed-review-and-incomplete-events). | **Implemented in prototype; partially tested.** Short tests do not establish sustained continuous operation, full recovery or reliability for every patient. Retry limits, longer operation and reconciliation after prolonged interruptions remain open. |
| R3 | Classify readings Normal, Warning or Critical with ML | The saved Random Forest model and metadata are in `models/`. `docs/results/first_model.md` records a patient-grouped holdout evaluation. `docs/api_automated_tests_2026-11-09.md` records two saved-model checks. | **Implemented and evaluated on synthetic data; partial overall evidence.** Labels are rule-generated and results are not clinical validation. The [18 November comparison](results/model_comparison_2026-11-18.md) records a single patient-grouped split against a Decision Tree and a most-frequent baseline. The saved-model audit verified that all 15 test patients were held out during fitting. Performance across groups remains to be assessed. |
| R4 | Alert the assigned clinician for a Critical reading, with patient ID, vitals and timestamp | `docs/alert_storage_tests_2026-11-10.md` records transaction, duplicate and live storage checks. `docs/clinician_access_tests_2026-11-10.md` and `docs/dashboard_tests_2026-11-10.md` record selected retrieval and display checks. `docs/alert_acknowledgement_tests_2026-11-13.md` records automated and manual acknowledgement checks. | **Implemented for stored and displayed alerts; partially tested.** External notification delivery is unfinished. Do not claim delivery beyond the local prototype. Further acknowledgement error and usability checks are needed. |
| R5 | Secure, access-controlled patient data | Clinician authentication and selected patient ownership checks are recorded in `docs/clinician_access_tests_2026-11-10.md`, `docs/patient_history_tests_2026-11-10.md`, `docs/threshold_tests_2026-11-13.md` and `docs/alert_acknowledgement_tests_2026-11-13.md`. `docs/data_quality_dashboard_tests_2026-11-17.md` records selected access checks for data-quality issues. | **Partially implemented and tested.** `/predict` and `/readings` now require a shared ingestion key. Targeted tests exercised missing, wrong, unconfigured and correct keys. HTTPS and broader security controls are unfinished. Patient reassignment and historical access policy require work. The selected tests are not a complete security assessment. |
| R6 | Keep patient reading and alert history | `docs/patient_history_tests_2026-11-10.md` records ordered history and ownership tests. `docs/alert_storage_tests_2026-11-10.md` records linked alert storage. The acknowledgement test record shows an updated status in history. | **Implemented; partially tested.** The live history response was not independently compared with every stored row. Reassignment and longer-term history behaviour need review. The acknowledgement status has no separate timestamp or audit trail. |
| R7 | Protect confidentiality; no real patient data | Synthetic generators and `data/DATA_CARD.md`; `.gitignore`; selected access tests in clinician and history records. | **Partial evidence.** The inspected generators create synthetic profiles and readings, but this is not a whole-project privacy audit. Confirm practice-data provenance, secrets, screenshots, retention and protection measures. The data card remains a draft. No real patient data should be used. |
| R8 | Visualise trends | `dashboard/app.py` displays history charts. `docs/dashboard_tests_2026-11-10.md` records chart checks, including seven P001 SpO2 values matching the history table to the displayed second on 13 November. | **Implemented; partially tested.** Closely timed points overlap, and fractional seconds were not shown in that chart table. Check other vitals, cases, refresh behaviour and usability. A later synthetic reading is outside that seven-row check. |
| R9 | Handle missing, delayed and anomalous readings without false or missed alerts | The [missing-data policy](missing-data-policy.md) records complete and incomplete ingestion, duplicate handling and selected quality review. Accepted unusual values remain stored and are flagged by field and reason. First receipt more than 15 seconds after measurement is flagged. Delayed Critical and rule-based alerts stay visible with their arrival status. The unusual, delayed Critical and delayed incomplete cases are documented in the [browser evidence](missing-data-policy.md#browser-verification-on-21-november-2026) and visible in one [synthetic dashboard screenshot](results/r9-browser-review-2026-11-21.png). Regression cases include the November audit values, old Normal and Critical readings, boundary times, retries and clinician access. | **Partially implemented and tested.** The selected ranges are for synthetic demonstrations. The 15-second window flagged 0 of 6 readings at three patients and 108 of 120 at 60 patients, even though both queues drained. Broader anomaly detection, silent sensors, clinical validation, correction and audit workflows remain open. |
| R10 | Configure per-patient alert thresholds | `docs/threshold_tests_2026-11-13.md` records automated authentication, ownership, boundary, separate-patient, alert-reason and retention checks. A live P001 reading triggered both model Critical and below-threshold rules. | **Partially implemented and tested.** Only an SpO2 minimum is configurable. Threshold-only behaviour has automated but not live demonstration evidence. Dashboard removal, changes, errors and usability need work. Test values are not clinical guidance. |
| R11 | Use and justify an emerging-technology architecture | FastAPI, a simulated feed, a saved model, SQLite and Streamlit are present. Short integration checks are recorded in the feed and dashboard test records. | **Prototype integration partially tested.** The [design](design-plan.md) explains the local architecture and its trade-offs. The [rehearsal](demo-rehearsal-2026-11-18.md) links the feed, API, model, SQLite and dashboard. Containers and remote deployment remain undemonstrated. |

## Dashboard verification on 25 November 2026

The [final verification record](dashboard-verification-2026-11-25.md)
documents 152 passing tests in 75.75 seconds on archived redesign tree
`7b6287a561ba66f1b2df86bd32821d536284d1a5`, ten integrated checks and
desktop and narrow browser captures. The [final audit verification](final-audit-verification.md)
records the separate dependency, full-suite, integration and browser checks.

| Requirements | Added evidence |
|---|---|
| R4, R6, R10 | The isolated P005 demonstration stored an 88% synthetic reading against a 90% demonstration minimum and displayed and acknowledged the linked complete alert. The identical retry preserved a single reading and alert. |
| R5, R7 | Both local clinician accounts were verified against isolated synthetic records. Each roster showed its own assignments, and a cross-assignment history request returned HTTP 404. |
| R8 | All six chart choices rendered with units and a UTC time axis. An unavailable glucose value appeared as unavailable. |
| R9 | The browser showed invalid, unusual, delayed and incomplete cases separately. The incomplete rule alert could be acknowledged. An unavailable feed review response appeared as an error. The 60-patient timing limitation remains. |

The [student’s manual laptop rehearsal](results/manual-rehearsal-2026-11-25/README.md)
is the primary P005 presentation and report evidence, supporting R4–R6
and R8–R10. CL001 saved the P005 threshold at 90% and acknowledged
the complete alert for `DEMO-P005-461082ff` and the separate rule alert
for `INCOMPLETE-P005-f4c7cd77`. Four historical delayed-reading flags
remained visible, and the historical P002 alert remained open. The
student did not rerun the automated suite during this rehearsal.

## Required outputs

| Output | Current evidence and next work |
|---|---|
| 1 - Compare approaches | [Approach evaluation](approaches.md) and the [recorded comparison](results/model_comparison_2026-11-18.md) compare a saved Random Forest, a Decision Tree and a most-frequent baseline. The forest caught 33 of 35 Critical-labelled readings on the recorded synthetic holdout. The 15 test patients were held out during fitting. This synthetic split may have influenced model selection. |
| 2 - Working integrated prototype | The feed, model, API and dashboard exist, with the partial test evidence above. Address and disclose outstanding reliability, access, data-quality and alert-delivery limitations. |
| 3 - Ethical, security, privacy, sustainability and societal implications | The [impact assessment](ethics-security-checklist.md) discusses errors, access, infrastructure and inclusion. Resource use and subgroup performance remain unmeasured. |
| 4 - Thorough testing and model evaluation | The 20 November full suite on the final working-tree code based on `dac72fa` reported **151 passed, 1 warning in 75.25 seconds** using a workspace temporary-folder workaround. The local HTTP and Streamlit AppTest rehearsal passed all ten checks. A 21 November full-suite rerun on the same R9 Python files reported **151 passed, 1 warning in 149.93 seconds**. A later full run on 21 November from clean commit `4bd97ca` reported **151 passed, 1 warning in 88.00 seconds** with zero failures. The warning was the Starlette TestClient `httpx` deprecation. The Windows runner used a temporary workspace folder for pytest and removed it successfully. See the [policy and test evidence](missing-data-policy.md#9-evidence-and-test-results) and earlier [140-pass record](demo-rehearsal-2026-11-18.md). |
| 5 - Technical report and Harvard references | `docs/report/` contains planning material. Develop and review the report, references, decisions, assumptions, evidence and limitations. |
| 6 - Ten-minute presentation and demonstration | `docs/report/presentation-plan.md` contains the walkthrough. The [fresh-database rehearsal](demo-rehearsal-2026-11-18.md) passed. The [25 November manual rehearsal](results/manual-rehearsal-2026-11-25/README.md) records the P005 walkthrough on the laptop. Rehearse the timing of the full presentation. |

## Evidence and maintenance notes

- The [test plan](test-plan.md) distinguishes recorded checks from outstanding verification. Update results when observed, and retain dates and links to evidence.
- Review the test plan's assumptions about anomalous readings. An unusual value alone does not establish that a sensor is faulty.
- Working submission deadline is Friday 11 December 2026 at 4 pm. Confirm the submission format and assessor access to the repository on Canvas or with the tutor.
- Keep AI-assistance records accurate, including the assistance received and the student's own work. Ask the tutor what assistance is permitted and how it should be declared.
- Do not claim that a reported result has been independently verified until it has been reproduced and documented.
