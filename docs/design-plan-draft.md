# Smart Vitals design plan — REVIEW DRAFT

**Status:** Assistant-prepared proposal, **not yet checked/approved or submitted**. Personalise and verify with tutor. Leave name and student ID for the student to enter.

## 1. Two approaches
Compare logistic regression and random forest against a majority-class baseline. Use 25% held-out patients (not random rows). Prioritise recall for Critical readings, then macro F1, false alarms, latency, explainability and complexity. Select from measured results rather than a guaranteed score.

## 2. Data
Generate synthetic records for roughly 90 fictitious patients with conditions/history mapped to Low, Medium and High risk. Simulate heart rate, SpO2, BP, temperature, and glucose only for diabetic patients, initially one reading per minute. Create labels from explicit *teaching* rules, not clinical diagnoses. Inject missing values, delayed timestamps, duplicate event IDs and impossible sensor values.

## 3. Model
Inputs: risk level, diabetes indicator, heart rate, SpO2, systolic/diastolic BP, temperature and applicable glucose. Use sklearn imputation and compare logistic regression with random forest; hold out patients unseen in training. Record accuracy, precision, recall, macro F1, Critical recall and confusion matrices. Critical recall >=0.90 is an aspiration, not an achieved result.

## 4. Architecture
A Python simulated edge sends timestamped JSON readings via HTTP to a local FastAPI server. FastAPI validates/deduplicates, loads a persisted sklearn model and writes to SQLite. A separate Streamlit dashboard calls clinician-protected API endpoints. Docker Compose is planned for reproducibility after the local pipeline works. No paid cloud or hardware is needed.

## 5. Alerts, history and dashboard
Each accepted reading is classified and stored with its patient and timestamp. Critical classifications trigger a logged alert with patient ID, recorded vitals, time and assigned clinician. SQLite stores full reading/alert history. The dashboard displays assigned patients, status, trends, alerts and patient-specific alert settings. Duplicate IDs must not create repeated alerts.

## 6. Security and privacy
Use fictitious patient IDs only. Store hashed demonstration passwords; require clinician login and check patient ownership on **every backend query**, not only by hiding a dashboard element. Keep secrets in local environment variables; exclude .env and databases with any credentials from Git. Use minimum necessary data, audit actions and documented educational limitations.

## 7. Ethical tension
Key tension: missed deterioration (false negatives) versus unnecessary notifications (alarm fatigue). Prioritising Critical recall can increase false alarms. Discuss synthetic-data bias, clinician oversight, patient confidentiality and energy/resource costs of local inference versus cloud services. The app makes educational classifications, not medical advice.

## 8. Architecture sketch

See `docs/architecture.png` (editable source: `docs/architecture.dot`).

## 9. Assumptions, risk and Plan B

Assume: 2 demo clinicians, 90 fictitious patient profiles, a sensor reading each minute, local-only use, and teaching-only thresholds. Biggest risk: integration work exceeds 42 hours. Plan B: prioritise one reliable end-to-end local simulator → API → trained model → SQLite → Streamlit workflow, then authorisation and R9 tests; postpone optional visual polish and containerisation. Do not use real data.
