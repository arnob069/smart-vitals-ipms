# Incomplete-event tests — 18 November 2026

## Scope

These checks used synthetic data in the local Smart Vitals prototype.

The prototype was changed to store selected incomplete events separately from complete model-classified readings. A present SpO2 value can be checked against a configured demonstration threshold. The rule-based result is separate from a model prediction.

## Automated tests

The full test suite reported:

**135 passed, 1 warning in 53.94 seconds.**

The warning concerns Starlette TestClient's deprecated use of `httpx` and remains unresolved.

Selected tests covered incomplete-event storage, threshold assessment, event-ID conflicts, clinician access and dashboard responses. Passing the suite does not prove clinical safety or complete handling of every missing-data case.

## Live direct API-to-dashboard check

One synthetic P001 event was submitted directly to the local API with the heart-rate field missing.

The dashboard was viewed as CL003, the clinician assigned to P001 for this check.

| Check | Observed result |
|---|---|
| Dashboard section | Event appeared under Stored incomplete events |
| Missing field | `heart_rate` |
| Synthetic SpO2 | 85 |
| Configured demonstration threshold | 90 |
| SpO2 assessment | `below_threshold` |
| Rule-based alert status | `open` |
| Separation | Event appeared separately from complete-reading alerts |
| Dashboard wording | The section stated that incomplete events had not received a full-model prediction |

Event ID: `DEMO-INCOMPLETE-c6f6ad83744e4f7596d9889eb54768dd`

The SpO2 value and threshold were used for synthetic testing and are not clinical guidance.

## Limitations

- This was one direct API-to-dashboard check. It did not demonstrate the complete feed-to-dashboard path.
- The event remains in the local database as synthetic demonstration data.
- A rule-based alert does not establish that all deterioration is detected.
- Alert acknowledgement for incomplete events remains unfinished.
- Missing identifiers, silent sensors, delayed events and the complete correction and audit workflow require further work.
- The model and thresholds are not clinically validated.
- R9 remains partially implemented and tested; it must not be marked complete from this check alone.