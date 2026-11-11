
import pandas as pd
from pathlib import Path

# Input and output files
input_file = Path("data/risk_assessed_readings.csv")
output_file = Path("data/patient_alerts.csv")

# Load risk assessment results
df = pd.read_csv(input_file)

print("SMART VITALS - ALERT GENERATION")
print("--------------------------------")

# Define alert messages for each category
alert_messages = {
    "NORMAL": "No prototype threshold breach detected",
    "REVIEW": "Observation flagged for review",
    "HIGHER_CONCERN": "Higher-priority observation review",
    "INSUFFICIENT_DATA": "Incomplete data - check measurements"
}

# Define alert priority
alert_priorities = {
    "NORMAL": 0,
    "REVIEW": 1,
    "HIGHER_CONCERN": 2,
    "INSUFFICIENT_DATA": 3
}

# Check that all risk levels are recognised
unknown = set(df["risk_level"].dropna()) - set(alert_messages)

if unknown or df["risk_level"].isna().any():
    raise ValueError(
        f"Unknown or missing risk levels: {unknown}"
    )

# Generate alert information
df["alert_message"] = df["risk_level"].map(
    alert_messages
)

df["alert_priority"] = df["risk_level"].map(
    alert_priorities
)

# Identify observations requiring attention
df["alert_required"] = (
    df["risk_level"] != "NORMAL"
)

# Save the results
df.to_csv(output_file, index=False)

# Display summary
print("\nAlert summary:")
print(df["risk_level"].value_counts())

print("\nTotal observations:", len(df))
print("Alerts requiring attention:",
      df["alert_required"].sum())

print("\nResults saved to:", output_file)
print("Alert generation completed!")
