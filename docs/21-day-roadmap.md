# Smart Vitals — 21-day implementation roadmap

**Module:** CMS22301 · **Project:** Smart Vitals IPMS · **Planned start:** 5 November 2026 · **Working sessions:** 21 × 2 hours = 42 hours

**Submission deadline advised in lecturer guidance:** Friday 11 December 2026, 16:00 (check Canvas; the earlier assessment brief says TBA).

This is a *plan*, not a progress report. The AI assistant may prepare files, but no software feature is complete until you run it, review the result, and record evidence. Adjust the sequence if blockers occur. Explain and acknowledge permitted AI assistance according to university rules.

## Milestones

- **Week 1 (Days 1–7):** environment, requirements, synthetic data, fault handling, first model, comparison and saving the model.
- **Week 2 (Days 8–14):** API, persistence, alerts, live feed, dashboard, history and clinician access.
- **Week 3 (Days 15–21):** thresholds, robustness, packaging, complete evaluation, ethics, report and demonstration.

## Daily plan

### Day 01 — Thu 05 Nov 2026: Define scope and prepare environment

- **ChatGPT prepares:** Audit starter; provide planning, architecture and preflight script.
- **You do on Windows:** Extract starter; install Python/VS Code packages; run the preflight and foundation tests; review scope.
- **Learn:** project folders, virtual environments, requirements, AI disclosure.
- **Verify:** Script checks installed libraries and demo CSV; foundation tests pass; record actual output.
- **Requirements/outputs:** R1–R11 (planning), Outputs 1–6.
- **Evidence/deliverable:** Validated local setup, design draft, architecture, progress entry.
- **Your 2-hour allocation:** 20m read + 45m install + 35m verify + 20m notes.

### Day 02 — Fri 06 Nov 2026: Data contract and synthetic patient design

- **ChatGPT prepares:** Implement patient schema, synthetic condition/history-to-risk mapping and data dictionaries.
- **You do on Windows:** Read schema and generate small example patient cohort; inspect risk and diabetes fields.
- **Learn:** schema vs readings; risk group vs reading status; synthetic-only datasets.
- **Verify:** Test risk groups, unique patient IDs, clinician assignment and diabetes-only glucose.
- **Requirements/outputs:** R1, R7.
- **Evidence/deliverable:** Patient schema, synthetic profiles, tests.
- **Your 2-hour allocation:** 20m learn + 55m run + 30m test + 15m notes.

### Day 03 — Sat 07 Nov 2026: Synthetic vital-sign dataset

- **ChatGPT prepares:** Implement reproducible dataset generator and documented label rules.
- **You do on Windows:** Run generator for 90 patients × 60 readings; inspect CSV and label counts.
- **Learn:** random seed, class imbalance, rules vs clinical scores.
- **Verify:** Re-run with same seed; check no real details, status labels, all vital units.
- **Requirements/outputs:** R1, R2, R3, R7.
- **Evidence/deliverable:** Own synthetic CSV, generator, data card.
- **Your 2-hour allocation:** 20m learn + 55m run + 30m inspect + 15m log.

### Day 04 — Sun 08 Nov 2026: Sensor faults and data cleaning

- **ChatGPT prepares:** Implement controlled dropouts, delays, duplicates, impossible values and validator.
- **You do on Windows:** Run fault injection and read error logs; discuss expected behaviours.
- **Learn:** missing vs not-applicable glucose; data quality vs patient deterioration.
- **Verify:** Test dropout, stale timestamps, repeat IDs, impossible SpO2; document outcomes.
- **Requirements/outputs:** R2, R7, R9.
- **Evidence/deliverable:** Fault simulator, validation tests.
- **Your 2-hour allocation:** 20m learn + 55m execute + 30m tests + 15m log.

### Day 05 — Mon 09 Nov 2026: Notebook baseline and patient-group splitting

- **ChatGPT prepares:** Adapt lecturer notebook to own dataset while preserving original teaching cells.
- **You do on Windows:** Launch notebook, complete explanation exercises, execute baseline and group split.
- **Learn:** X/y features, no patient-ID leakage, unseen-patient split.
- **Verify:** Verify patients do not overlap in train and test; save baseline evidence.
- **Requirements/outputs:** R3, Output 4.
- **Evidence/deliverable:** Completed baseline and documented grouped test split.
- **Your 2-hour allocation:** 20m learn + 60m notebook + 25m verify + 15m log.

### Day 06 — Tue 10 Nov 2026: Two candidate ML models

- **ChatGPT prepares:** Prepare logistic regression and random forest training pipelines.
- **You do on Windows:** Train both, save output and compare metrics.
- **Learn:** imputation, pipelines, macro F1, Critical recall and false alarms.
- **Verify:** Run grouped validation and confusion matrices; note class-specific errors.
- **Requirements/outputs:** R3, R9, Outputs 1, 4.
- **Evidence/deliverable:** Trained candidates and comparison results.
- **Your 2-hour allocation:** 20m learn + 60m execute + 25m interpret + 15m log.

### Day 07 — Wed 11 Nov 2026: Select and persist model

- **ChatGPT prepares:** Prepare model persistence, feature metadata, predict function and tests.
- **You do on Windows:** Select using actual test metrics; save/reload; give a sample prediction.
- **Learn:** joblib artifacts, exact column order, model limitations.
- **Verify:** Prediction consistent before/after load; missing-value handling; no fabricated target.
- **Requirements/outputs:** R3, R9, Outputs 1, 4.
- **Evidence/deliverable:** Selected model, model card, ADR and reusable inference.
- **Your 2-hour allocation:** 20m learn + 55m run + 30m tests + 15m notes.

### Day 08 — Thu 12 Nov 2026: First FastAPI ingestion endpoint

- **ChatGPT prepares:** Implement /health and /readings endpoints, request schemas and inference hook.
- **You do on Windows:** Run uvicorn; open /docs; POST one valid reading and inspect response.
- **Learn:** HTTP, JSON, endpoints, Pydantic validation.
- **Verify:** Health responds; valid JSON classified; invalid JSON receives controlled error.
- **Requirements/outputs:** R2, R3, R11.
- **Evidence/deliverable:** Working local API and API tests.
- **Your 2-hour allocation:** 20m learn + 60m execute + 25m test + 15m log.

### Day 09 — Fri 13 Nov 2026: SQLite persistence

- **ChatGPT prepares:** Add database models/tables for patients, clinicians, readings, thresholds and alerts.
- **You do on Windows:** Run migration/initialization, POST readings, inspect saved rows.
- **Learn:** SQL tables, relationships, persistence and indexes.
- **Verify:** Restart API and confirm history remains; ensure patient-to-clinician links.
- **Requirements/outputs:** R1, R5, R6.
- **Evidence/deliverable:** Persistent SQLite history and tests.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m test + 15m notes.

### Day 10 — Sat 14 Nov 2026: Critical alert engine

- **ChatGPT prepares:** Implement alert routing and acknowledgement status, structured timestamps.
- **You do on Windows:** Send Normal/Warning/Critical examples; review alerts and recipient.
- **Learn:** event triggers, consistency and alert fatigue.
- **Verify:** Critical creates one patient/vitals/time/clinician alert; other statuses do not.
- **Requirements/outputs:** R3, R4, R6.
- **Evidence/deliverable:** End-to-end alert creation tests.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m test + 15m notes.

### Day 11 — Sun 15 Nov 2026: Continuous simulator to API

- **ChatGPT prepares:** Build timed HTTP sender, speed-up demo mode and retry queue.
- **You do on Windows:** Run simulator and API in separate terminals; watch live arrivals.
- **Learn:** timed ingestion, network errors, retry and timestamps.
- **Verify:** 10 patients × 10 minutes yields expected valid readings (test mode); simulate network failure.
- **Requirements/outputs:** R2, R6, R9, R11.
- **Evidence/deliverable:** Working continuous ingestion and short evidence video/screens.
- **Your 2-hour allocation:** 20m learn + 65m execute + 20m test + 15m notes.

### Day 12 — Mon 16 Nov 2026: Clinician dashboard basics

- **ChatGPT prepares:** Implement Streamlit page with patient list, current vitals and risk flags.
- **You do on Windows:** Start dashboard; select patients; compare interface with API data.
- **Learn:** web app state and API calls, clinically readable views.
- **Verify:** Patient list and latest measurements match database.
- **Requirements/outputs:** R1, R5, R8.
- **Evidence/deliverable:** Dashboard v0.1 and screenshot.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m test + 15m log.

### Day 13 — Tue 17 Nov 2026: Trends and history panels

- **ChatGPT prepares:** Add Plotly trends, configurable filters and alert history panel.
- **You do on Windows:** Review graphs for heart rate, SpO2, BP, temperature and applicable glucose.
- **Learn:** time-series display and historical queries.
- **Verify:** Charts show correct timestamps and values; glucose shown only when relevant.
- **Requirements/outputs:** R6, R8.
- **Evidence/deliverable:** Historical graphs and alert list.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m verify + 15m notes.

### Day 14 — Wed 18 Nov 2026: Clinician authentication and authorisation

- **ChatGPT prepares:** Add locally-scoped demo users, password hashing and API-side ownership enforcement.
- **You do on Windows:** Log in as clinician A and B; try accessing the other clinician’s patient.
- **Learn:** authentication vs authorisation; least privilege; API not just UI enforcement.
- **Verify:** 403/404 on forbidden patient; no unprotected sensitive endpoints; no secrets in git.
- **Requirements/outputs:** R5, R7.
- **Evidence/deliverable:** Working demo login, negative access tests.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m security tests + 15m log.

### Day 15 — Thu 19 Nov 2026: Per-patient thresholds

- **ChatGPT prepares:** Add threshold persistence and configurable escalation; log threshold changes.
- **You do on Windows:** Adjust one patient threshold and replay a known synthetic input.
- **Learn:** threshold policy vs ML decision; audit trails.
- **Verify:** Only selected patient behaviour changes; invalid/unsafe entries rejected.
- **Requirements/outputs:** R4, R9, R10.
- **Evidence/deliverable:** Threshold editor and regression tests.
- **Your 2-hour allocation:** 20m learn + 60m run + 25m test + 15m log.

### Day 16 — Fri 20 Nov 2026: Reliability and malformed data

- **ChatGPT prepares:** Harden idempotency, stale readings, buffering and quality warnings.
- **You do on Windows:** Inject duplicate/delayed/out-of-range/null events and inspect dashboard alerts.
- **Learn:** idempotency, stale data, quality flags, no invented observations.
- **Verify:** T7–T10 plus retry tests; confirm no duplicate clinical alerts.
- **Requirements/outputs:** R2, R4, R6, R9.
- **Evidence/deliverable:** Reliability test suite and evidence table.
- **Your 2-hour allocation:** 20m learn + 55m run + 30m tests + 15m notes.

### Day 17 — Sat 21 Nov 2026: Architecture and packaging

- **ChatGPT prepares:** Prepare Dockerfiles/docker compose or documented local equivalent if Docker unavailable.
- **You do on Windows:** Run from clean environment, follow README, check API and dashboard connectivity.
- **Learn:** containers, environment variables, tradeoffs, reproducibility.
- **Verify:** Health and smoke tests using the documented startup path.
- **Requirements/outputs:** R11, Output 2.
- **Evidence/deliverable:** Documented run procedure, architecture ADR, package.
- **Your 2-hour allocation:** 20m learn + 55m run + 30m verify + 15m log.

### Day 18 — Sun 22 Nov 2026: Full acceptance tests and evaluation

- **ChatGPT prepares:** Collect all requirement tests, ML confusion matrices and latency measurements.
- **You do on Windows:** Run all pytest tests; execute manual T1–T15 and capture genuine screenshots.
- **Learn:** difference between unit/integration/evaluation tests and evidence.
- **Verify:** Every R1–R11 has a pass, failure or explicit open issue; no skipped tests hidden.
- **Requirements/outputs:** R1–R11, Output 4.
- **Evidence/deliverable:** Requirements evidence matrix and test report.
- **Your 2-hour allocation:** 15m learn + 65m tests + 25m evidence + 15m log.

### Day 19 — Mon 23 Nov 2026: Ethics, security and limitations

- **ChatGPT prepares:** Prepare threat model and evidence-based research outline for ethics/sustainability discussion.
- **You do on Windows:** Review decisions and add your interpretation and credible references.
- **Learn:** UK GDPR principles, synthetic limitations, false negatives vs alert fatigue.
- **Verify:** Audit credentials, URLs, access logs, data card and limitations.
- **Requirements/outputs:** R5, R7, R11, Outputs 1, 3, 5.
- **Evidence/deliverable:** Ethics notes, threat model and referenced limitations.
- **Your 2-hour allocation:** 20m learn + 55m review + 30m audit + 15m notes.

### Day 20 — Tue 24 Nov 2026: Report drafting and repository review

- **ChatGPT prepares:** Assemble technical report structure based on actual design, tests and results.
- **You do on Windows:** Review every section in your own words, verify sources, push project, test README.
- **Learn:** explaining architecture, model evaluation, Harvard references, AI transparency.
- **Verify:** Clone/archive fresh copy; follow README; check reference accuracy and report evidence.
- **Requirements/outputs:** Outputs 1, 2, 3, 4, 5.
- **Evidence/deliverable:** Reviewed report draft and reproducible GitHub repository.
- **Your 2-hour allocation:** 15m learn + 65m review + 25m checks + 15m log.

### Day 21 — Wed 25 Nov 2026: Live demo rehearsal and release audit

- **ChatGPT prepares:** Draft 10-minute speaking plan, examiner questions and final checklist.
- **You do on Windows:** Rehearse with a timer; demonstrate simulated Critical alert, history and 403 access.
- **Learn:** oral explanations and limitations; robust fallback demonstration.
- **Verify:** Complete live demo dry run; check Canvas deliverables, deadlines and AI disclosure.
- **Requirements/outputs:** R1–R11, Outputs 2, 5, 6.
- **Evidence/deliverable:** Demo script, final checklist, release candidate.
- **Your 2-hour allocation:** 15m prepare + 60m rehearsal + 30m audit + 15m log.

## Risk controls

1. Do not spend all available time polishing model scores while the interface and alerts are missing. Build an early *walking skeleton*.
2. Track *Critical-class recall*, false Criticals and macro F1 on **unseen patients**; a high overall accuracy can conceal missed alerts.
3. Validate sensor values **before** model inference; impossible values produce data-quality logs, not an invented medical alert.
4. Data can arrive late or twice; use an immutable event/message ID and UTC event timestamps; deduplicate at storage and alert boundaries.
5. A clinician threshold override should be logged and cannot silently erase an ML Critical finding; document precedence and test it.
6. Prefer local API + SQLite + Streamlit; Docker is a later packaging goal, not a reason to block core development. APIs already meet R11 if justified.
7. Target completion by 25 November, leaving the remaining time before 11 December for unexpected blockers and tutor feedback.
8. No real patient data. Do not claim clinical validity, security certification or deployment readiness.

## Progress convention

Status for every deliverable: **Not started / Prepared but unverified / Verified on your PC / Blocked**. Save the actual command, output, screenshot and date under `docs/results/`. Continue to the next step only after verifying the key acceptance criteria.
