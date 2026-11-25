# Clinician dashboard

`app.py` runs in Streamlit and uses the local FastAPI service on port 8000 by default. Sign in with a locally created synthetic clinician account. Use the sidebar to navigate.

| View | What it shows |
|---|---|
| Overview | The assigned roster, open alerts, data quality counts, and the selected patient's latest stored complete reading and SpO₂ chart. |
| Patient details | Latest stored vital signs, all six chart choices, reading history, and the patient's demonstration SpO₂ minimum. Chart points use UTC and represent stored measurements. |
| Alert centre | Complete-reading alerts and separate incomplete-event rule alerts. Choose an open event and acknowledge it in the matching panel. |
| Data quality | Rejected feed submissions, flags on accepted readings, and stored incomplete events. An unavailable view displays an error. |

The Overview loads history for the selected patient. The authorised API returns profiles in the roster and history through a separate patient-specific request. Wide record tables scroll independently. The educational prototype uses simulated patient data.

On Windows, run `python -m streamlit run dashboard/app.py --server.address 127.0.0.1` from the repository root. This lets Python resolve `dashboard.presentation` from the project's namespace package. The dashboard loads its local CSS through `st.html` and uses Altair for the vitals charts. See the [verified versions and startup check](../docs/final-audit-verification.md).

See the [Windows setup](../README.md#run-the-local-prototype), [P005 walkthrough](../docs/report/presentation-plan.md#p005-browser-walkthrough), and [redesign decisions](../docs/dashboard-redesign.md). The [earlier dashboard test record](../docs/dashboard_tests_2026-11-10.md) documents the baseline interface.
