
import pandas as pd
from pathlib import Path

# File paths
input_file = Path("data/clean_readings.csv")
output_file = Path("data/risk_assessed_readings.csv")

# Load validated sensor readings
df = pd.read_csv(input_file)

print("SMART VITALS - PATIENT RISK ASSESSMENT")
print("--------------------------------------")


def assess_risk(row):
    """
    Classify a simulated observation using
    educational, rule-based thresholds.
    """

    hr = row["heart_rate"]
    spo2 = row["spo2"]
    temp = row["temperature"]
    systolic = row["systolic_bp"]

    # Missing data cannot be reliably classified
    if pd.isna([hr, spo2, temp, systolic]).any():
        return "INSUFFICIENT_DATA"

    # Higher concern: any measurement in this band
    if (
        hr < 50 or hr > 120
        or spo2 < 92
        or temp < 35 or temp >= 39
        or systolic < 90 or systolic >= 160
    ):
        return "HIGHER_CONCERN"

    # Review: any measurement in this band
    if (
        hr < 60 or hr > 100
        or spo2 < 95
        or temp < 36 or temp >= 38
        or systolic < 100 or systolic >= 140
    ):
        return "REVIEW"

    # Otherwise, all four values are in normal bands
    return "NORMAL"


# Apply assessment to every observation
df["risk_level"] = df.apply(
    assess_risk,
    axis=1
)

# Count each category
print("\nRisk assessment results:")
print(df["risk_level"].value_counts())

# Save results
df.to_csv(output_file, index=False)

print("\nTotal observations assessed:", len(df))
print("Results saved to:", output_file)
print("\nRisk assessment completed!")
