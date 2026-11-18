# Smart Vitals design

The local prototype uses only synthetic profiles and readings. Profiles record conditions and history, which inform an educational Low, Medium or High risk score. The [data card](../data/DATA_CARD.md) documents the generators and labels.

## Architecture

```mermaid
flowchart LR
    Feed["Python synthetic feed and local queue"] -->|"HTTP JSON"| API["FastAPI"]
    API --> Model["Saved Random Forest"]
    API --> DB["SQLite readings, alerts and profiles"]
    Dashboard["Streamlit clinician dashboard"] -->|"HTTP API requests"| API
```

The simulator acts as the reading source. Validation, inference and storage run locally on the API side. The queue supports selected retry and review cases. Running locally keeps the demonstration self-contained. Containerisation and remote deployment remain outside the demonstrated architecture.

## Classification and alerts

The API classifies complete readings as Normal, Warning or Critical. Critical readings can create stored alerts for the assigned clinician. A configurable SpO2 minimum also contributes to alert decisions. Selected incomplete events are recorded separately and can trigger a separate SpO2 rule. The [model comparison](results/model_comparison_2026-11-18.md) and [missing-data policy](missing-data-policy.md) document the evidence and limits.

## Access, trade-offs and next work

The dashboard requests patient data through authenticated clinician endpoints with ownership checks. The feed and prediction routes use a shared key. The clinician routes use individual demo accounts. Both services use loopback HTTP for a local demonstration. The model missed two Critical-labelled readings on the recorded split, and lowering missed detections can increase clinician workload from false alarms. The [requirements matrix](requirements-test-matrix.md) tracks evidence and unresolved work.
