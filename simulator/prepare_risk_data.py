
import pandas as pd
from pathlib import Path

# Define file locations
input_file = Path("data/detected_readings.csv")
output_file = Path("data/clean_readings.csv")

# Load Day 3 detection results
df = pd.read_csv(input_file)

print("SMART VITALS - PATIENT MONITORING SYSTEM")
print("RISK ASSESSMENT DATA PREPARATION")
print("--------------------------------")

# Check required columns
required_columns = [
    "patient_id",
    "timestamp",
    "heart_rate",
    "spo2",
    "temperature",
    "systolic_bp",
    "diastolic_bp",
    "fault_detected"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns: {missing_columns}"
    )

# Convert the fault labels to Boolean values
df["fault_detected"] = (
    df["fault_detected"]
    .astype(str)
    .str.lower()
    .map({"true": True, "false": False})
)

if df["fault_detected"].isna().any():
    raise ValueError("Invalid fault labels found.")

# Separate flagged and unflagged readings
clean_df = df[df["fault_detected"] == False].copy()
faulty_df = df[df["fault_detected"] == True].copy()

# Remove detector metadata from the clean dataset
clean_df = clean_df.drop(
    columns=["fault_detected", "actual_injected_fault"],
    errors="ignore"
)

# Save clean readings
clean_df.to_csv(output_file, index=False)

print("Total readings:", len(df))
print("Flagged sensor readings:", len(faulty_df))
print("Unflagged readings:", len(clean_df))

print("\nClean dataset saved:")
print(output_file)

print("\nData preparation completed!")
