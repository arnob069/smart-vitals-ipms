# Model comparison — 18 November 2026

## Purpose

Compare the saved Random Forest with a Decision Tree and a most-frequent-label baseline using the project's synthetic dataset.

## Method

- Dataset: `data/ml_readings.csv`
- Dataset SHA-256: `68d7871c21ed0359ba5867b9769ec3db943e8bf1e1f3b049d1accb43db795d78`
- Saved model: `models/first_model.joblib`
- Saved model SHA-256: `c284dcc6421fe0f9761ecf3ca340a36938a04d094704e2585d54105868e2dbce`
- Split: `GroupShuffleSplit`, `test_size=0.25`, `random_state=42`
- Training set: 45 patients and 1,350 readings
- Test set: 15 patients and 450 readings
- Patient overlap between sets: 0
- Test labels: 148 Normal, 267 Warning and 35 Critical
- Features: diabetic, heart_rate, spo2, systolic_bp, diastolic_bp, temperature, glucose and risk_score
- Missing numeric values for the Decision Tree were handled with median imputation fitted on the training set.
- Decision Tree settings: `max_depth=5`, `class_weight="balanced"`, `random_state=42`.
- The baseline predicted the most frequent label in the training set.
- The Random Forest was loaded from the existing saved model.

Environment reported by the script: Python 3.14.4, scikit-learn 1.9.1, pandas 3.1.1 and NumPy 2.5.4.

Command:

`python scripts/compare_models.py`

## Results

| Measure | Most-frequent baseline | Decision Tree | Saved Random Forest |
|---|---:|---:|---:|
| Accuracy | 0.329 | 0.782 | 0.969 |
| Macro F1 | 0.165 | 0.760 | 0.968 |
| Critical recall | 0.000 | 0.771 | 0.943 |
| Critical readings caught | 0/35 | 27/35 | 33/35 |
| Critical readings missed | 35/35 | 8/35 | 2/35 |
| Normal readings classified Warning or Critical | 0/148 | 90/148 | 12/148 |

## Interpretation

On this test set, the saved Random Forest caught more Critical-labelled readings and incorrectly flagged fewer Normal readings than the tested Decision Tree.

The Random Forest missed two Critical-labelled readings. Both were classified as Warning. It also classified 12 Normal-labelled readings as Warning.

The most-frequent baseline did not flag Normal readings, but it also missed all 35 Critical-labelled readings. Its lack of false alarms should therefore not be interpreted as good monitoring performance.

These results support retaining the Random Forest for the current prototype, subject to the limitations below.

## Saved-model training provenance

A read-only audit verified that the 15 test patients were held out when the saved Random Forest was fitted. Reconstructing the notebook split from the fingerprinted dataset gave 45 training patients (1,350 readings) and 15 test patients (450 readings), with zero overlap. The notebook fits the imputer and forest on the training partition. The saved imputer medians matched that partition, and the saved bootstrap samples reproduced the node counts and class proportions at all 37,718 nodes across 200 trees using those training rows. The metadata example matched the first held-out row. The model and dataset fingerprints above matched the audited files.

## Limitations

- This comparison used one patient-grouped holdout, not repeated evaluation.
- The Decision Tree used one chosen depth and was not comprehensively tuned.
- The 15 test patients were excluded from fitting. Results from this split were available during project development and may have influenced model selection. Treat this as a patient-held-out evaluation on one synthetic split. A fresh patient group would be needed for an evaluation independent of that selection.
- The labels were generated using synthetic rules rather than clinical ground truth.
- The scores do not establish clinical validity or safety.
- The comparison did not alter the saved model or dataset.