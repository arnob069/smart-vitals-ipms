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

## Limitations

- This comparison used one patient-grouped holdout, not repeated evaluation.
- The Decision Tree used one chosen depth and was not comprehensively tuned.
- The saved Random Forest was evaluated on the notebook's recorded split. The dataset and model training provenance should be confirmed before describing this as an independent holdout.
- Comparing models on this test set can inform the project discussion, but selecting or tuning a model using the same test set limits its value as a final unbiased evaluation.
- The labels were generated using synthetic rules rather than clinical ground truth.
- The scores do not establish clinical validity or safety.
- The comparison did not alter the saved model or dataset.