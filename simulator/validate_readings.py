
import pandas as pd

# Load the simulated readings
df = pd.read_csv("data/synthetic_readings.csv")

print("SMART VITALS - DATA VALIDATION")
print("--------------------------------")

# Check missing values
print("\nMissing values per column:")
print(df.isnull().sum())

# Check duplicate readings
duplicates = df.duplicated(
    subset=["patient_id", "timestamp"]
).sum()

print("\nDuplicate patient timestamps:", duplicates)

# Check blood pressure values
invalid_bp = (
    (df["systolic_bp"] < 40) |
    (df["systolic_bp"] > 300) |
    (df["diastolic_bp"] < 20) |
    (df["diastolic_bp"] > 200) |
    (df["systolic_bp"] <= df["diastolic_bp"])
)

print("\nInvalid blood pressure readings:",
      invalid_bp.sum())

# Show available columns
print("\nAvailable columns:")
print(df.columns.tolist())

print("\nValidation check completed!")

# Check heart rate
invalid_hr = (
    (df["heart_rate"] < 20) |
    (df["heart_rate"] > 250)
)

# Check oxygen saturation
invalid_spo2 = (
    (df["spo2"] < 50) |
    (df["spo2"] > 100)
)

# Check body temperature
invalid_temp = (
    (df["temperature"] < 25) |
    (df["temperature"] > 45)
)

print("\nADDITIONAL VITAL SIGN VALIDATION")
print("--------------------------------")

print("Invalid heart rate readings:",
      invalid_hr.sum())

print("Invalid SpO2 readings:",
      invalid_spo2.sum())

print("Invalid temperature readings:",
      invalid_temp.sum())

# Combine all validation checks
invalid_any = (
    invalid_bp |
    invalid_hr |
    invalid_spo2 |
    invalid_temp
)

print("\nTotal readings with invalid vital signs:",
      invalid_any.sum())
