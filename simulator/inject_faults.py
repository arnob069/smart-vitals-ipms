
import pandas as pd
import random

# Make the experiment reproducible
random.seed(42)

# Load original readings
df = pd.read_csv("data/synthetic_readings.csv")

# Create a copy to protect the original data
faulty_df = df.copy()

# Select 5% of readings for fault injection
fault_count = int(len(df) * 0.05)

fault_indices = random.sample(
    range(len(df)), fault_count
)

# Inject unrealistic sensor values
for index in fault_indices:
    fault_type = random.choice([
        "heart_rate",
        "spo2",
        "temperature"
    ])

    if fault_type == "heart_rate":
        faulty_df.loc[index, "heart_rate"] = 350

    elif fault_type == "spo2":
        faulty_df.loc[index, "spo2"] = 120

    elif fault_type == "temperature":
        faulty_df.loc[index, "temperature"] = 65

# Save the modified dataset separately
faulty_df.to_csv(
    "data/faulty_readings.csv",
    index=False
)

print("SMART VITALS - SENSOR FAULT SIMULATION")
print("--------------------------------------")
print("Total readings:", len(df))
print("Injected faults:", fault_count)
print("Fault percentage: 5%")
print("\nSaved: data/faulty_readings.csv")
