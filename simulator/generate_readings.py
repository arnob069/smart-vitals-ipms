
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Locate the project folders
PROJECT_ROOT = Path(__file__).resolve().parent.parent
PATIENT_FILE = PROJECT_ROOT / "data" / "synthetic_patients.csv"
OUTPUT_FILE = PROJECT_ROOT / "data" / "synthetic_readings.csv"

READINGS_PER_PATIENT = 30

# Use a fixed seed so results can be reproduced
random.seed(42)


def generate_vitals(risk_group):
    """Generate simulated vital signs for one patient."""

    if risk_group == "High":
        heart_rate = random.randint(85, 120)
        spo2 = random.randint(90, 97)
        temperature = round(random.uniform(36.5, 38.5), 1)
        systolic = random.randint(125, 165)
        diastolic = random.randint(80, 105)

    elif risk_group == "Medium":
        heart_rate = random.randint(70, 105)
        spo2 = random.randint(94, 99)
        temperature = round(random.uniform(36.2, 37.8), 1)
        systolic = random.randint(110, 145)
        diastolic = random.randint(70, 95)

    else:
        heart_rate = random.randint(60, 95)
        spo2 = random.randint(96, 100)
        temperature = round(random.uniform(36.1, 37.4), 1)
        systolic = random.randint(100, 130)
        diastolic = random.randint(60, 85)

    return heart_rate, spo2, temperature, systolic, diastolic


def main():
    # Load the existing patient profiles
    with open(PATIENT_FILE, "r", newline="", encoding="utf-8") as file:
        patients = list(csv.DictReader(file))

    if not patients:
        raise ValueError("No patient records were found.")

    readings = []
    start_time = datetime(2026, 11, 1, 8, 0)

    for patient in patients:
        for reading_number in range(READINGS_PER_PATIENT):
            heart_rate, spo2, temperature, systolic, diastolic = (
                generate_vitals(patient["risk_group"])
            )

            timestamp = start_time + timedelta(hours=reading_number)

            readings.append({
                "patient_id": patient["patient_id"],
                "timestamp": timestamp.isoformat(),
                "heart_rate": heart_rate,
                "spo2": spo2,
                "temperature": temperature,
                "systolic_bp": systolic,
                "diastolic_bp": diastolic
            })

    # Save all simulated readings
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "patient_id",
                "timestamp",
                "heart_rate",
                "spo2",
                "temperature",
                "systolic_bp",
                "diastolic_bp"
            ]
        )
        writer.writeheader()
        writer.writerows(readings)

    print(f"Patients loaded: {len(patients)}")
    print(f"Readings generated: {len(readings)}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
