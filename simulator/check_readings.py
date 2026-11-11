
import pandas as pd

# Load the readings generated on Day 2
df = pd.read_csv("data/synthetic_readings.csv")

print("SMART VITALS - DAY 3 DATA CHECK")
print("--------------------------------")

print("Total readings:", len(df))
print("Unique patients:", df["patient_id"].nunique())
print("Missing values:", df.isnull().sum().sum())

# Display the available columns
print("\nColumn names:")
print(df.columns.tolist())

# Display numeric measurement statistics
print("\nVital sign statistics:")
print(df.select_dtypes(include="number").describe())

# Display the first five readings
print("\nFirst five readings:")
print(df.head())
