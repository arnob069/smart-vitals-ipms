# Data card — Smart Vitals synthetic data

Status: working draft based on the generators and CSV files inspected on 13 November 2026. Review the provenance note and confirm any sources used when choosing ranges and rules. This prototype is educational and is not clinically validated.

## Purpose and provenance

The project uses artificial patient profiles and simulated observations to develop and test a remote-monitoring prototype. The files described below are produced by project scripts; they are not described as measurements collected from patients. The assessment prohibits real patient data. The inspected generators do not identify an external dataset as an input. This does not establish where the range choices or rules were originally inspired: the author must check their development history and cite any sources actually used. No external-dataset licence is claimed here.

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

The saved results in `docs/results/first_model.md` report a patient-grouped test split: 450 observations from 15 held-out patients, with accuracy 0.969, macro F1 0.968 and Critical recall 0.943. These are results against synthetic rule-generated labels under that split, not clinical validation. Refer to the results file and confusion matrix for the full evaluation and errors.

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

## Limitations and follow-up

- Random samples and simple independent ranges do not represent physiological relationships, patient diversity, sensor behaviour or changes over time adequately for clinical use.
- The model can learn the same artificial rules used to create its labels; strong scores on this synthetic dataset do not establish real-world generalisation, safety or clinical usefulness.
- The profile score, vital ranges, anomaly rate, labels and any demonstration thresholds are educational assumptions, not clinical guidance.
- Confirm and cite any resources that informed the generators and thresholds; document any other practice datasets separately with their source, licence, fields and actual use. Their provenance has not been established by this inspection.
- Keep the student’s AI-assistance record current and describe the student’s own review and verification accurately.
