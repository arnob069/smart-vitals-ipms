
import pandas as pd

# Load the datasets
df = pd.read_csv("data/ml_readings.csv")
patients = pd.read_csv("data/synthetic_patients.csv")

print("SMART VITALS - ML DATASET VALIDATION")
print("------------------------------------")

# Test 1: Expected dataset size
assert len(df) == 1800
assert df["patient_id"].nunique() == 60
print("PASS: Dataset size and patient count")

# Test 2: Unique event IDs
assert df["event_id"].is_unique
assert df["event_id"].notna().all()
print("PASS: Event IDs are unique")

# Test 3: Glucose for diabetic patients
diabetic = df[df["diabetic"] == 1]
non_diabetic = df[df["diabetic"] == 0]

assert diabetic["glucose"].notna().all()
assert non_diabetic["glucose"].isna().all()

print("PASS: Glucose recorded only for diabetic patients")

# Test 4: Valid classification labels
valid_statuses = {"Normal", "Warning", "Critical"}

assert df["status"].isin(valid_statuses).all()
print("PASS: All classification labels are valid")

# Test 5: Check one-minute intervals
df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True
)

for patient_id, group in df.groupby("patient_id"):
    times = group.sort_values("timestamp")["timestamp"]
    differences = times.diff().dropna()

    assert (
        differences == pd.Timedelta(minutes=1)
    ).all(), f"Invalid interval for {patient_id}"

print("PASS: Readings are one minute apart")

# Test 6: Match patient profiles
patient_lookup = patients.set_index("patient_id")

for _, row in df.iterrows():
    patient = patient_lookup.loc[row["patient_id"]]

    assert row["risk_level"] == patient["risk_group"]
    assert row["diabetic"] == patient["diabetic"]

print("PASS: Readings match patient profiles")

print("\nALL ML DATASET TESTS PASSED!")
