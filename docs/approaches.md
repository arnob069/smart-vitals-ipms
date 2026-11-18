# Comparison of approaches

## Purpose

This document compares approaches used or considered for Smart Vitals. The project is an educational prototype using synthetic patient data. Its results must not be interpreted as clinical validation.

## 1. Model comparison

The classification task is to label a synthetic reading as Normal, Warning or Critical.

Three approaches were compared:

1. **Most-frequent baseline:** always predicts the most common training label. It does not use the vital-sign values to make a meaningful assessment.
2. **Decision Tree:** uses a sequence of learned decision rules. The tested tree used a maximum depth of five and balanced class weights.
3. **Random Forest:** combines predictions from multiple decision trees. The existing saved model uses 200 trees and balanced class weights.

### Evaluation method

The comparison used `data/ml_readings.csv` and a patient-grouped split. Readings from the same patient were not placed in both the training and test sets.

- Training: 45 synthetic patients and 1,350 readings.
- Testing: 15 different synthetic patients and 450 readings.
- Patient overlap: zero.
- Test labels: 148 Normal, 267 Warning and 35 Critical.
- Split settings: `GroupShuffleSplit`, `test_size=0.25`, `random_state=42`.

The Decision Tree and baseline were trained on the training patients. The Random Forest was loaded from the existing saved model. The Decision Tree used median imputation fitted on its training data.

The comparison script and detailed output are:

- `scripts/compare_models.py`
- `docs/results/model_comparison_2026-11-18.md`

### Results

| Measure | Most-frequent baseline | Decision Tree | Saved Random Forest |
|---|---:|---:|---:|
| Accuracy | 0.329 | 0.782 | 0.969 |
| Macro F1 | 0.165 | 0.760 | 0.968 |
| Critical recall | 0.000 | 0.771 | 0.943 |
| Critical readings caught | 0/35 | 27/35 | 33/35 |
| Critical readings missed | 35/35 | 8/35 | 2/35 |
| Normal readings classified Warning or Critical | 0/148 | 90/148 | 12/148 |

### Interpretation

The baseline predicted Normal for every test reading. It did not flag any Normal readings incorrectly, but it missed all 35 Critical-labelled readings. It is useful as a simple comparison, but its performance is unsuitable for the prototype's monitoring objective.

The tested Decision Tree caught 27 of 35 Critical-labelled readings. Its rules can be easier to inspect than those of a forest, but this particular tree classified 90 of 148 Normal-labelled readings as Warning.

The saved Random Forest caught 33 of 35 Critical-labelled readings. It classified the remaining two Critical readings as Warning and classified 12 Normal readings as Warning.

The Random Forest performed best on the measures reported for this test set. It is retained for the current prototype because it missed fewer Critical-labelled readings and incorrectly flagged fewer Normal-labelled readings than the tested Decision Tree.

### Limitations of the comparison

- This was one patient-grouped holdout, not repeated evaluation.
- The Decision Tree was tested with one chosen depth. Other settings may produce different results.
- The [saved-model audit](results/model_comparison_2026-11-18.md#saved-model-training-provenance) verified that the 15 test patients were held out during fitting. Results from this synthetic split may have influenced model selection.
- Comparing models on this test set can inform the discussion, but choosing or tuning a model using the same test set limits its value as a final unbiased evaluation.
- The labels were generated using synthetic rules, not clinical ground truth. Strong performance may partly reflect the relationship between those rules and the input features.
- The results do not establish clinical safety, real-world performance or fairness across real patient groups.
- Model size, prediction speed and performance on real edge hardware have not been measured in this comparison.
- A Decision Tree can be more straightforward to inspect, but interpretability was not formally evaluated in this experiment.
- A five-fold result reported by an external reviewer has not yet been reproduced in this project and is not treated here as a verified result.

## 2. Processing architecture

The prototype uses a **local API-based architecture**:

1. A Python simulator generates synthetic readings.
2. The feed sends readings to the local FastAPI application and uses a local queue for selected retry and review cases.
3. The API uses a saved model for complete readings and stores records in SQLite.
4. A Streamlit dashboard retrieves data from protected clinician endpoints.

The feed, API, database and dashboard run locally for the demonstration. This is not an implemented cloud deployment or wearable-device system.

### Alternatives considered

| Criterion | Local API prototype | Edge processing on a patient device | Cloud processing |
|---|---|---|---|
| Current project status | Implemented locally and partially tested | Not implemented | Not implemented |
| Network dependence | Components communicate through local API requests; feed queue supports selected local retry cases | Could process some data on the device, depending on design | Depends on connectivity to the remote service |
| Data location | Synthetic records are stored in local SQLite databases | Would depend on the device and synchronisation design | Would depend on the hosting and data-storage design |
| Updating the model | Update the local saved model and application | Would require a device update mechanism | Could potentially be updated centrally |
| Resource use and sustainability | Not measured | Device energy and hardware requirements not measured | Server, network and energy costs not measured |
| Privacy and security | Selected clinician access controls exist; broader security remains unfinished | Would require device security and access controls | Would require secure transmission, access controls and hosting arrangements |

### Architecture decision

The local API approach is retained for the prototype because it integrates the simulator, model, storage and clinician dashboard in a form that can be developed and demonstrated on one computer.

This does not establish that a local deployment is the best choice for a real monitoring service. A real deployment would require further work on reliability, security, data protection, clinical oversight, usability and operational responsibilities.

Docker and container orchestration have not been implemented. They are possible future deployment options, not a claim about the current system.

## 3. Future evaluation

If time permits, repeat the model evaluation across multiple patient-grouped splits and document the settings and results. This can show how performance varies with different groups of held-out synthetic patients.

The report should discuss the strengths and weaknesses of each approach, not just select the model with the highest accuracy.