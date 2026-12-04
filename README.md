# Smart Vitals Intelligent Patient Monitoring System

## Project details

- **Project:** Smart Vitals — Intelligent Patient Monitoring System
- **Student:** Md Akiduzzaman Arnob
- **Student ID:** 98088024
- **University:** Ravensbourne University London
- **Module:** Intelligent System and Emerging Technologies
- **Module code:** CMS22301
- **Tutor:** Dr Saima Abdullah

Smart Vitals is a local educational prototype for MedLink Community Health Trust. A Python feed sends synthetic readings to FastAPI. Complete readings pass through a saved Random Forest for Normal, Warning or Critical classification. SQLite stores readings and alerts. Clinicians sign in to Streamlit to review their assigned patients, trends, alerts and per-patient SpO2 thresholds.

Selected incomplete events appear separately in the dashboard. An available SpO2 value below the configured demonstration threshold can create a separate rule-based alert. See the [missing-data policy](docs/missing-data-policy.md).

The redesigned Streamlit workspace has four views: Overview, Patient details, Alert centre and Data quality. The [dashboard guide](dashboard/README.md) explains the controls and the [presentation plan](docs/report/presentation-plan.md) includes the P005 walkthrough.

## Contribution and AI use

I designed and developed this educational prototype. AI tools supported my learning, research and documentation drafting.

## Run the local prototype

On Windows, open PowerShell in the repository root. If this is a fresh checkout, create and activate a virtual environment, then install the dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is unavailable, run the commands with `.\.venv\Scripts\python.exe` in place of `python` from the repository root. The API and feed need the same `SMART_VITALS_INGESTION_KEY`. Generate it in PowerShell and open two child windows so both inherit it. Keep the key out of screenshots and files.

```powershell
$env:SMART_VITALS_INGESTION_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
Start-Process powershell
Start-Process powershell
```

Use one child for the API and one for the feed. Activate your virtual environment in each if needed. Clinician sign-in uses its own credentials.

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [FastAPI Swagger UI](http://127.0.0.1:8000/docs). API startup creates the schema. For a fresh local database, load the checked-in synthetic profiles from a second PowerShell terminal. This import skips existing patient IDs and preserves their assignments.

```powershell
@"
import csv
from app.database import get_connection

with open("data/synthetic_patients.csv", encoding="utf-8", newline="") as profiles:
    connection = get_connection()
    try:
        with connection:
            connection.executemany(
                "INSERT INTO patients (patient_id, age, diabetic, hypertension, heart_disease, "
                "previous_admission, clinician_id, risk_group) VALUES "
                "(:patient_id, :age, :diabetic, :hypertension, :heart_disease, "
                ":previous_admission, :clinician_id, :risk_group) "
                "ON CONFLICT(patient_id) DO NOTHING",
                csv.DictReader(profiles),
            )
    finally:
        connection.close()
"@ | python -
```

Run `python -m app.create_clinician` to create a local account for an assigned clinician ID such as `CL001` for P005 or `CL003` for P001. Choose the password locally in the prompt.

With the API still running, start the dashboard from the repository root in a third terminal and open [the dashboard](http://127.0.0.1:8501).

```powershell
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Run the feed in the child terminal that inherited the key.

```powershell
python -m simulator.live_feed
```

The feed sends a finite set of rounds. See the [simulator guide](simulator/README.md) for queued retries and review. Run the automated suite with `python -m pytest -q`.

## Rehearse the demonstration

Run `python -m scripts.demo_check` from the repository root. The script starts a loopback API on a free port, uses fresh synthetic databases, and drives the Streamlit dashboard in its test runner. It generates temporary credentials locally and prints only the results. See the [presentation plan](docs/report/presentation-plan.md) for the browser walkthrough and what to explain.

Use the student's [25 November laptop rehearsal](docs/results/manual-rehearsal-2026-11-25/README.md) as the primary P005 evidence for the presentation and report. The [Stage 4 verification record](docs/dashboard-verification-2026-11-25.md) separately documents the 152-test run on the archived redesign and its controlled browser and integration checks. The student did not rerun the suite during the laptop rehearsal. See the [final audit verification](docs/final-audit-verification.md) for the release dependency and regression checks.

## Model and evidence

| Measure | Most-frequent baseline | Decision Tree | Saved Random Forest |
|---|---:|---:|---:|
| Critical recall | 0.000 | 0.771 | 0.943 |
| Macro F1 | 0.165 | 0.760 | 0.968 |

The scores come from one synthetic patient-grouped split. The Random Forest caught 33 of 35 Critical-labelled readings. See the [comparison method and limitations](docs/results/model_comparison_2026-11-18.md), [requirements and test evidence](docs/requirements-test-matrix.md), [data card](data/DATA_CARD.md), [assumptions](docs/assumptions.md) and [references](docs/report/references.md).

Use synthetic data only. The prototype has no clinical validation, external alert delivery or demonstrated production deployment.
