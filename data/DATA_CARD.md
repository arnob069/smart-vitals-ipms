# Data card — Smart Vitals synthetic data

This card documents the repository generators, the CSVs inspected on 13 November 2026 and the subsequently recorded model provenance. Smart Vitals is an educational prototype and lacks clinical validation.

## Purpose and provenance

The prototype uses synthetic patient profiles and synthetic vital-sign readings. The repository's [profile generator](../simulator/generate_patients.py), [batch reading generator](../simulator/generate_readings.py) and [ML reading generator](../simulator/generate_ml_readings.py) define the generated fields, ranges and rules. The reading generators take the project’s synthetic profiles as input. The assessment prohibits real patient data.

The [starter audit](../docs/starter-audit.md) identifies `demo_vitals.csv` as a synthetic practice file supplied with the university starter materials. The saved model was trained on the project-generated `ml_readings.csv`. The starter file's original generation method and licence are unverified.

## Patient profiles

`simulator/generate_patients.py` uses random seed 42 to create 60 profiles in `data/synthetic_patients.csv`, with IDs P001–P060 and simulated assignment to CL001, CL002 or CL003. Ages are sampled from 18–90. Diabetes, hypertension and previous admission are sampled as binary flags; heart disease is sampled with weights 80:20 for absent versus present. These are programming assumptions, not population prevalence estimates.

The script assigns a history-based risk group using one point each for age 65 or above, diabetes, hypertension and previous admission, and two points for heart disease. Scores of 0–1 are Low, 2–3 Medium and 4 or more High. The inspected file contains 20 Low, 29 Medium and 11 High profiles; 26 have the diabetes flag. This educational score is not a validated clinical risk score.

## Two different reading datasets

| Dataset | Generator and observed size | Timing and fields | Purpose |
|---|---|---|---|
| `data/synthetic_readings.csv` | `simulator/generate_readings.py`; 1,800 rows, 30 per profile | Hourly from 1 November 2026 08:00, using a timestamp without a timezone. Patient ID, timestamp, heart rate, SpO2, temperature and systolic/diastolic blood pressure. | Earlier batch simulation and fault-processing experiments. |
| `data/ml_readings.csv` | `simulator/generate_ml_readings.py`; 1,800 rows, 30 per profile | One-minute intervals from 1 November 2026 08:00 UTC. Adds event ID, risk level, diabetes flag, glucose and status. | Synthetic model training and evaluation. |

Both reading generators use seed 42 and sample vital signs from ranges based on the profile's risk group. The ML generator records glucose only when the diabetes flag is 1; an empty glucose field for other profiles means not applicable, not sensor dropout. It independently introduces an extreme in approximately 7% of generated observations, but the number actually produced depends on the seeded run. The generator scripts define the precise ranges. Neither dataset should be interpreted as a realistic patient trajectory or actual clinical observations.

## ML labels and evaluation

The ML generator assigns `Critical` if any of its educational critical rules is met; otherwise it assigns `Warning` if any warning rule is met, and `Normal` otherwise. `simulator/generate_ml_readings.py` is the definitive source for all boundaries and their equality rules. These labels are computed from the simulated measurements; they are not diagnoses or clinician-labelled ground truth. The inspected ML file has 813 Normal, 869 Warning and 118 Critical rows.

The separate batch script `src/risk_assessment.py` uses different educational rules and the labels `NORMAL`, `REVIEW`, `HIGHER_CONCERN` and `INSUFFICIENT_DATA`; these are not the ML training labels.

The [recorded model comparison](../docs/results/model_comparison_2026-11-18.md#saved-model-training-provenance) links the saved model and training CSV to their hashes. Its patient-grouped test split contains 450 observations from 15 held-out patients. The Random Forest achieved 96.9% accuracy, 96.8% macro F1 and 94.3% Critical recall (33 of 35). These results measure agreement with synthetic labels on one split, which informed model selection. The [earlier evaluation](../docs/results/first_model.md) records the confusion matrix.

## Fields and units

| Field | Meaning |
|---|---|
| `patient_id`, `clinician_id` | Synthetic identifiers for a patient and assigned clinician. |
| `age` | Simulated age in years. |
| `diabetic`, `hypertension`, `heart_disease`, `previous_admission` | Simulated binary history flags: 0 absent, 1 present. |
| `risk_group` / `risk_level` | Profile's educational Low, Medium or High history-based group. In the ML file it is named `risk_level`. |
| `event_id`, `timestamp` | Simulated observation identifier and observation time; see the dataset-specific timezone distinction above. |
| `heart_rate` | Beats per minute. |
| `spo2` | Oxygen saturation percentage. |
| `temperature` | Degrees Celsius. |
| `systolic_bp`, `diastolic_bp` | Blood pressure in mmHg. |
| `glucose` | Blood glucose in mg/dL; blank for non-diabetic profiles in the ML dataset. |
| `status` | Rule-generated ML target: Normal, Warning or Critical. |

## Fault experiments and storage

`simulator/inject_faults.py` copies the earlier `synthetic_readings.csv`, selects 5% of its rows with seed 42 and replaces one of heart rate, SpO2 or temperature with an impossible value. It writes `data/faulty_readings.csv` separately. This particular script does not establish dropout, delay or duplicate rates, and a batch experiment does not by itself prove live-feed resilience. See the relevant test records for what was actually exercised.

The CSV files are local project data; the application also stores operational records in local SQLite databases. See `.gitignore` and the project documentation for repository and database handling. Generated data and manually added test events may differ, so counts above apply to the CSV files inspected on 13 November 2026, not necessarily to the live database.

## Limitations

- Random samples and simple independent ranges do not represent physiological relationships, patient diversity, sensor behaviour or changes over time adequately for clinical use.
- The model can learn the same artificial rules used to create its labels; strong scores on this synthetic dataset do not establish real-world generalisation, safety or clinical usefulness.
- The profile score, vital ranges, anomaly rate, labels and any demonstration thresholds are educational assumptions, not clinical guidance.
- The verified project records establish how the data and labels were generated. The origins of individual range and rule choices beyond their documented implementation remain unverified.
