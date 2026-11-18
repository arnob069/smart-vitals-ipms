# Test plan and evidence

The [requirements matrix](requirements-test-matrix.md) tracks implementation and evidence for R1 to R11. Run the existing automated tests using `python -m pytest -q` from the repository root. Use synthetic data and local demonstration accounts for manual checks.

| Area | Recorded evidence | Outstanding verification |
|---|---|---|
| Feed and recovery | [Short feed run](live_feed_test_2026-11-10.md) and [outage recovery](feed_recovery_test_2026-11-10.md). | Measure sustained ingestion and reconcile queued, accepted and review counts across interruptions. |
| Classification | [First model](results/first_model.md) and [model comparison](results/model_comparison_2026-11-18.md). | Confirm training provenance and assess errors across patient groups. |
| Alerts, access, history and thresholds | [Alert storage](alert_storage_tests_2026-11-10.md), [clinician access](clinician_access_tests_2026-11-10.md), [history](patient_history_tests_2026-11-10.md), [dashboard](dashboard_tests_2026-11-10.md) and [thresholds](threshold_tests_2026-11-13.md). | Extend live threshold checks and verify limitations around reassignment, history and access protection. |
| Incomplete events and retries | [Historical rejection record](missing_reading_tests_2026-11-17.md), [direct API check](incomplete_event_tests_2026-11-18.md) and [latest feed and retry evidence](missing-data-policy.md#7-feed-review-and-incomplete-events). | Verify additional delay and validation cases. Define alert policy for delayed events, silent sensors and corrections, and evaluate acknowledgement and audit needs. |
| Local architecture | [Current design](design-plan.md) and [fresh-database rehearsal](demo-rehearsal-2026-11-18.md). | Rehearse the interactive browser demonstration and verify setup on the presentation machine. |

Record the command or manual steps, environment, expected and observed results, and any warnings. Keep dated records when behaviour changes.
