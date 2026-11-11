
import pandas as pd
from pathlib import Path

# Load generated alert results
file_path = Path("data/patient_alerts.csv")
df = pd.read_csv(file_path)

print("SMART VITALS - RISK AND ALERT TESTING")
print("-------------------------------------")

# Test 1: Check dataset size
assert len(df) == 1710, "Unexpected number of readings"
print("PASS: Dataset contains 1710 observations")

# Test 2: Check risk categories
valid_levels = {
    "NORMAL",
    "REVIEW",
    "HIGHER_CONCERN",
    "INSUFFICIENT_DATA"
}

assert df["risk_level"].isin(valid_levels).all()
print("PASS: All risk categories are valid")

# Test 3: Check alert messages
assert df["alert_message"].notna().all()
print("PASS: All observations have alert messages")

# Test 4: Check alert priorities
expected_priorities = {
    "NORMAL": 0,
    "REVIEW": 1,
    "HIGHER_CONCERN": 2,
    "INSUFFICIENT_DATA": 3
}

assert (
    df["alert_priority"] ==
    df["risk_level"].map(expected_priorities)
).all()

print("PASS: Alert priorities match risk levels")

# Test 5: Check alert flags
expected_flags = df["risk_level"] != "NORMAL"

assert (
    df["alert_required"].astype(str).str.lower() ==
    expected_flags.astype(str).str.lower()
).all()

print("PASS: Alert flags are correct")

# Test 6: Check total alert count
alert_count = expected_flags.sum()

assert alert_count == 440, (
    f"Expected 440 alerts, found {alert_count}"
)

print("PASS: 440 observations require attention")

print("\nALL TESTS PASSED!")
