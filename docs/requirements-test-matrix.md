# Requirements-to-features-and-tests matrix (planning draft)

**Status:** Expected behaviour only. None of the complete-app tests below have been verified yet.

| ID | Intended feature | Acceptance test | Planned file/location |
|---|---|---|---|
| R1 | Risk groups derived from synthetic conditions/history | T13: Low/Medium/High assigned, stored and visible | `simulator/profiles.py`, `tests/test_profiles.py` |
| R2 | Continuous simulated sensor JSON to API | T1: 10 patients × 10 minutes = 100 received events | `simulator/feed.py`, `app/main.py` |
| R3 | sklearn model returns Normal/Warning/Critical | T2: patient-group held-out metrics; each status available | `notebooks/`, `src/inference.py` |
| R4 | Critical alert assigned clinician, with vitals + timestamp | T3: one critical event produces correct stored alert | `app/alerts.py`, `tests/test_alerts.py` |
| R5 | Clinician-specific access controls | T4: clinician A cannot query B's patient (403/404) | `app/auth.py`, API tests |
| R6 | Persistent histories of readings and alerts | T5: reload DB and verify chronological history | `app/db.py`, history tests |
| R7 | Synthetic-only inputs, privacy controls | T14: data scan + no demo secrets committed + access checks | `data/DATA_CARD.md`, `.gitignore`, privacy checklist |
| R8 | Patient vital trend graphs | T6: show matching stored values and timestamps | `dashboard/app.py`, screenshots |
| R9 | Dropout, anomaly, delay, duplicate and outage handling | T7–T10 and T15: no false/duplicate alert, no dropped valid event | `src/validation.py`, `app/`, reliability tests |
| R10 | Per-patient threshold editor | T11: change P001 threshold without affecting P002 | `app/thresholds.py`, dashboard tests |
| R11 | Justified API / container architecture | T12: reproducible startup + API health/readings test | `app/main.py`, architecture ADR, optional compose |

**Testing caution:** Missing glucose for a non-diabetic patient is *not* a sensor dropout. Physically impossible values (e.g. SpO2 = 150%) are data-quality faults, not a medical Critical determination. An authentic Critical measurement must still produce an alert. Exact anomaly/late-data policies must be documented and checked against tests, not assumed.

**Existing starter tests:** `tests/test_model.py` exercises a saved model only after notebook Step 8. Without model artifacts they SKIP. New foundation tests are separate and do not prove R3 or R9 end to end.
