
import pandas as pd

# Load original and faulty datasets
original = pd.read_csv("data/synthetic_readings.csv")
df = pd.read_csv("data/faulty_readings.csv")

print("SMART VITALS - AUTOMATIC FAULT DETECTION")
print("---------------------------------------")

# Detect implausible sensor values
invalid_hr = (
    (df["heart_rate"] < 20) |
    (df["heart_rate"] > 250)
)

invalid_spo2 = (
    (df["spo2"] < 50) |
    (df["spo2"] > 100)
)

invalid_temp = (
    (df["temperature"] < 25) |
    (df["temperature"] > 45)
)

invalid_bp = (
    (df["systolic_bp"] < 40) |
    (df["systolic_bp"] > 300) |
    (df["diastolic_bp"] < 20) |
    (df["diastolic_bp"] > 200) |
    (df["systolic_bp"] <= df["diastolic_bp"])
)

# Combine all detection rules
detected_faults = (
    invalid_hr |
    invalid_spo2 |
    invalid_temp |
    invalid_bp
)

# Create a detection label
df["fault_detected"] = detected_faults

# Identify rows changed by fault injection
sensor_columns = [
    "heart_rate",
    "spo2",
    "temperature",
    "systolic_bp",
    "diastolic_bp"
]

if len(original) != len(df):
    raise ValueError("Dataset row counts do not match.")

if not original[
    ["patient_id", "timestamp"]
].equals(df[["patient_id", "timestamp"]]):
    raise ValueError("Patient or timestamp order differs.")

actual_faults = (
    original[sensor_columns]
    .ne(df[sensor_columns])
    .any(axis=1)
)

# Calculate detection performance
tp = (detected_faults & actual_faults).sum()
fp = (detected_faults & ~actual_faults).sum()
fn = (~detected_faults & actual_faults).sum()
tn = (~detected_faults & ~actual_faults).sum()

accuracy = (tp + tn) / len(df) * 100
precision = tp / (tp + fp) * 100 if tp + fp else 0
recall = tp / (tp + fn) * 100 if tp + fn else 0

print("\nTotal readings:", len(df))
print("Actual injected faults:", actual_faults.sum())
print("Detected faulty readings:", detected_faults.sum())

print("\nDETECTION PERFORMANCE")
print("---------------------")
print("True positives:", tp)
print("False positives:", fp)
print("False negatives:", fn)
print("True negatives:", tn)

print(f"\nAccuracy: {accuracy:.2f}%")
print(f"Precision: {precision:.2f}%")
print(f"Recall: {recall:.2f}%")

# Save results
df["actual_injected_fault"] = actual_faults

df.to_csv(
    "data/detected_readings.csv",
    index=False
)

print("\nResults saved to data/detected_readings.csv")
