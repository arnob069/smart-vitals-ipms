# FastAPI application

`main.py` validates reading submissions and uses the saved model for complete readings. `reading_store.py` stores readings and alerts, while `incomplete_store.py` records selected incomplete events and their separate SpO2 assessments. `clinician_api.py` serves authenticated patient history, alerts, thresholds and data-quality views. `database.py` defines the SQLite schema.

The sensor routes use a shared ingestion key, while the clinician routes use individual demonstration accounts. See the [local setup](../README.md#run-the-local-prototype) and [missing-data policy](../docs/missing-data-policy.md).
