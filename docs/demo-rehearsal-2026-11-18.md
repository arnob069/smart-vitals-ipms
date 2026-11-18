# Synthetic demo rehearsal and tests, 18 November 2026

## Full suite

The full suite reported **140 passed, 1 warning in 67.18 seconds** using the project virtual environment. The managed Windows environment denied access to folders created with the default restrictive permissions. The run used a temporary runner that created accessible test folders. It exited successfully. Starlette TestClient still warns that its use of httpx is deprecated.

Targeted runs also passed 16 ingestion and retry tests and 20 feed review, clinician access and dashboard tests.

## Fresh-database rehearsal

Entry point: `python -m scripts.demo_check`. The rehearsal used a local HTTP server, fresh SQLite databases, temporary accounts, the saved model, and Streamlit's AppTest runner instead of a manual browser. The final run used the same temporary-folder workaround for dependencies, exited successfully and removed the demo databases.

| Check | Observed |
|---|---|
| Ingestion protection | A submission without a key returned HTTP 401. |
| Feed queue | Two accepted events cleared. The rejected event moved to review, leaving one review item and zero pending. |
| Critical classification | The saved model classified the complete example as Critical. Its assigned clinician received one stored alert. |
| Incomplete event and retry | An event without heart rate produced one separate SpO2 rule alert. Retrying with explicit null heart rate confirmed the same event. |
| Invalid field | Synthetic SpO2 of 123 was rejected with HTTP 422. The clinician review reason identified the SpO2 field. |
| Clinician isolation | A different clinician saw neither alert. |
| Dashboard connection | The assigned clinician signed in and loaded the dashboard from the local API. |
| Dashboard alert | The incomplete rule alert was displayed as open. |
| Receipt delay | The dashboard displayed at least 360 seconds between measurement and receipt. |
| Acknowledgement | The assigned clinician acknowledged the incomplete alert from the dashboard. |

The first rehearsal exposed a Windows file lock during cleanup. The feed and clinician review code now close the SQLite connections after use. The rehearsal covers one chosen synthetic case per path. Silent sensors, alert policy for late readings, wider anomaly detection, encrypted transport and external alert delivery remain open.
