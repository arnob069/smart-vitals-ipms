# First model results (07 Nov 2026)

- Data: `ml_readings.csv` (1800 rows, 8 feature columns)
- Predicting: `status`
- Test set: 450 rows, from 15 patients the model never saw

| Measure | Baseline | First model |
|---|---|---|
| accuracy | 0.329 | 0.969 |
| balanced accuracy | 0.333 | 0.954 |
| precision (macro) | 0.11 | 0.983 |
| recall (macro) | 0.333 | 0.954 |
| F1 (macro) | 0.165 | 0.968 |
| recall: Critical | 0.0 | 0.943 |

My target: Aim for at least 90% Critical recall on unseen patients

## Evaluation conditions and limitations
- The 25% test split holds out entire patients, not random rows.
- Normal / Warning / Critical training labels were generated using synthetic teaching rules, not clinical ground truth.
- High test accuracy would not demonstrate clinical safety; report missed Critical labels and false alarms.
- Non-diabetic glucose is not applicable and is imputed within the model pipeline; diabetes status is a separate feature.
- Risk levels use an ordered mapping Low=0, Medium=1, High=2; this is a modelling assumption.
- See first_model_confusion_matrix.png for the test-set confusion matrix.
