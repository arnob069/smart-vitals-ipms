# Assumptions log

All patient profiles and vital-sign readings are synthetic. The scoring and thresholds below are educational assumptions and lack clinical validation.

| Assumption | How the prototype uses it |
|---|---|
| Patient risk classification | The [profile generator](../simulator/generate_patients.py) scores age and recorded history to assign **Low**, **Medium** or **High** risk. Age 65 or over, diabetes, hypertension and previous admission contribute one point each. Heart disease contributes two. Scores of 0–1 are Low, 2–3 Medium and 4 or more High. |
| Reading severity classification | The [API](../app/main.py) applies the saved Random Forest to each accepted complete reading and returns **Normal**, **Warning** or **Critical**. The patient's risk group is a model input. A Critical reading does not change the patient's profile risk group. |
| Synthetic training labels | The [training-data generator](../simulator/generate_ml_readings.py) applies fixed rules to simulated vital signs. Any Critical rule takes precedence, followed by any Warning rule. Other readings are labelled Normal. The [data card](../data/DATA_CARD.md#ml-labels-and-evaluation) documents the training data and evaluation. |
| Patient-specific threshold alerting | The assigned clinician can save a minimum SpO₂ for a patient. A complete reading produces a stored alert if the model predicts Critical, its SpO₂ is strictly below the saved minimum, or both conditions apply. Selected incomplete readings skip the model and can produce a separate rule alert when a valid SpO₂ value is below the saved minimum. The setting applies to alerts and does not change training labels or model outputs. [Design](design-plan.md#classification-and-alerts) · [Missing-data policy](missing-data-policy.md) |
