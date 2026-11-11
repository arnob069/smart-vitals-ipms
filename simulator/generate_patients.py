
import csv
import random
from pathlib import Path

# Fixed seed for reproducible synthetic data
random.seed(42)

clinicians = ["CL001", "CL002", "CL003"]


def calculate_patient_risk(patient):
    """
    Assign a synthetic patient risk group
    using illustrative medical-history factors.

    This is an educational scoring method,
    not a clinically validated risk score.
    """

    score = 0

    if patient["age"] >= 65:
        score += 1

    if patient["diabetic"] == 1:
        score += 1

    if patient["hypertension"] == 1:
        score += 1

    if patient["heart_disease"] == 1:
        score += 2

    if patient["previous_admission"] == 1:
        score += 1

    if score >= 4:
        return "High"
    elif score >= 2:
        return "Medium"
    else:
        return "Low"


patients = []

for number in range(1, 61):

    patient = {
        "patient_id": f"P{number:03d}",
        "age": random.randint(18, 90),
        "diabetic": random.choice([0, 1]),
        "hypertension": random.choice([0, 1]),
        "heart_disease": random.choices(
            [0, 1],
            weights=[80, 20]
        )[0],
        "previous_admission": random.choice([0, 1]),
        "clinician_id": random.choice(clinicians)
    }

    # Calculate risk from the patient's history
    patient["risk_group"] = calculate_patient_risk(patient)

    patients.append(patient)


# Save synthetic patient profiles
output = Path("data/synthetic_patients.csv")
output.parent.mkdir(parents=True, exist_ok=True)

with output.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=patients[0].keys()
    )

    writer.writeheader()
    writer.writerows(patients)


print("SMART VITALS - PATIENT PROFILE GENERATION")
print("-----------------------------------------")
print("Patients generated:", len(patients))
print("Saved to:", output)

print("\nRisk group distribution:")

for risk in ["Low", "Medium", "High"]:
    count = sum(
        p["risk_group"] == risk
        for p in patients
    )
    print(f"{risk}: {count}")

print("\nFirst five patients:")

for patient in patients[:5]:
    print(patient)
