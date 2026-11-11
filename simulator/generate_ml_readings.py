"""Generate reproducible, synthetic ML training readings for Smart Vitals.

This is an educational simulator, not a clinical data source or diagnostic model.
It deliberately writes a NEW CSV so existing Day 2–4 results stay untouched.
"""

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PATIENT_FILE = PROJECT_ROOT / "data" / "synthetic_patients.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "ml_readings.csv"
READINGS_PER_PATIENT = 30
RANDOM_SEED = 42

FIELDS = [
    "event_id", "patient_id", "timestamp", "risk_level", "diabetic",
    "heart_rate", "spo2", "systolic_bp", "diastolic_bp",
    "temperature", "glucose", "status",
]


def generate_vitals(risk_group, diabetic, rng):
    """Generate plausible but artificial vital signs for one reading."""
    ranges = {
        "Low": ((63, 94), (96, 100), (36.2, 37.5), (102, 132), (65, 85), (85, 160)),
        "Medium": ((70, 106), (93, 99), (36.0, 38.1), (110, 150), (70, 95), (80, 215)),
        "High": ((78, 120), (90, 97), (35.8, 38.7), (115, 175), (72, 110), (70, 250)),
    }
    hr_range, spo2_range, temp_range, sbp_range, dbp_range, glu_range = ranges[risk_group]

    hr = rng.randint(*hr_range)
    spo2 = rng.randint(*spo2_range)
    temp = round(rng.uniform(*temp_range), 1)
    sbp = rng.randint(*sbp_range)
    dbp = rng.randint(*dbp_range)
    glucose = rng.randint(*glu_range) if diabetic else None

    # Occasional plausible-looking extreme readings to create Critical examples.
    # Separate sensor faults (missing, delayed, impossible) will be added in R9 tests.
    if rng.random() < 0.07:
        options = ["hr", "spo2", "temp", "sbp"]
        if diabetic:
            options.append("glucose")
        anomaly_type = rng.choice(options)
        if anomaly_type == "hr":
            hr = rng.choice([rng.randint(38, 44), rng.randint(131, 155)])
        elif anomaly_type == "spo2":
            spo2 = rng.randint(86, 89)
        elif anomaly_type == "temp":
            temp = round(rng.uniform(39.0, 40.2), 1)
        elif anomaly_type == "sbp":
            sbp = rng.randint(180, 200)
        elif anomaly_type == "glucose":
            glucose = rng.choice([rng.randint(50, 59), rng.randint(250, 300)])

    return hr, spo2, sbp, dbp, temp, glucose


def label_reading(hr, spo2, sbp, dbp, temp, glucose):
    """Teaching-only labels; NOT clinically validated decision thresholds."""
    critical = (
        hr < 45 or hr > 130 or spo2 < 90 or temp < 35 or temp >= 39
        or sbp < 90 or sbp >= 180 or dbp < 50 or dbp >= 120
        or (glucose is not None and (glucose < 60 or glucose >= 250))
    )
    if critical:
        return "Critical"
    warning = (
        hr < 60 or hr > 100 or spo2 < 95 or temp < 36 or temp >= 38
        or sbp < 100 or sbp >= 140 or dbp < 60 or dbp >= 90
        or (glucose is not None and (glucose < 80 or glucose >= 180))
    )
    return "Warning" if warning else "Normal"


def main():
    rng = random.Random(RANDOM_SEED)
    with PATIENT_FILE.open(newline="", encoding="utf-8") as f:
        patients = list(csv.DictReader(f))
    if not patients:
        raise ValueError("Patient profile CSV is empty")

    required = {"patient_id", "risk_group", "diabetic"}
    missing = required.difference(patients[0])
    if missing:
        raise ValueError(f"Patient CSV missing columns: {sorted(missing)}")

    patient_ids = [p["patient_id"] for p in patients]
    if len(set(patient_ids)) != len(patient_ids):
        raise ValueError("Duplicate patient IDs in patient profiles")

    start = datetime(2026, 11, 1, 8, 0, tzinfo=timezone.utc)
    readings = []
    for patient in patients:
        patient_id = patient["patient_id"]
        risk = patient["risk_group"]
        if risk not in {"Low", "Medium", "High"}:
            raise ValueError(f"Invalid risk group for {patient_id}: {risk}")
        if patient["diabetic"] not in {"0", "1"}:
            raise ValueError(f"Invalid diabetes flag for {patient_id}")
        diabetic = int(patient["diabetic"])

        for sequence in range(1, READINGS_PER_PATIENT + 1):
            hr, spo2, sbp, dbp, temp, glucose = generate_vitals(risk, diabetic, rng)
            readings.append({
                "event_id": f"EVT-{patient_id}-{sequence:04d}",
                "patient_id": patient_id,
                "timestamp": (start + timedelta(minutes=sequence - 1)).isoformat(),
                "risk_level": risk,
                "diabetic": diabetic,
                "heart_rate": hr,
                "spo2": spo2,
                "systolic_bp": sbp,
                "diastolic_bp": dbp,
                "temperature": temp,
                "glucose": glucose if diabetic else "",
                "status": label_reading(hr, spo2, sbp, dbp, temp, glucose),
            })

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(readings)

    print("SMART VITALS - SYNTHETIC ML DATA GENERATION")
    print("------------------------------------------")
    print("Patients loaded:", len(patients))
    print("Readings generated:", len(readings))
    print("Unique event IDs:", len(set(r["event_id"] for r in readings)))
    print("Glucose recorded for non-diabetic patients:", sum(bool(r["glucose"]) for r in readings if not r["diabetic"]))
    print("Class distribution:")
    for status in ("Normal", "Warning", "Critical"):
        print(f"  {status}: {sum(r['status'] == status for r in readings)}")
    print("Saved to:", OUTPUT_FILE)
    print("Existing synthetic_readings.csv was not changed.")


if __name__ == "__main__":
    main()
