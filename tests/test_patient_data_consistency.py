"""Read-only checks for the Smart Vitals synthetic patient/reading datasets.

CMS22301 - verification of patient history-based grouping (R1) and
patient identifiers across the existing readings (part of R2).

Run from the project root:
    python tests/test_patient_data_consistency.py
or:
    python -m pytest tests/test_patient_data_consistency.py -v

Does NOT generate, change, delete, or overwrite CSV files.
"""

from pathlib import Path
import re
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATIENTS_CSV = ROOT / "data" / "synthetic_patients.csv"
READINGS_CSV = ROOT / "data" / "synthetic_readings.csv"

HISTORY_FLAGS = (
    "diabetic", "hypertension", "heart_disease", "previous_admission"
)
PATIENT_COLUMNS = (
    "patient_id", "age", *HISTORY_FLAGS, "clinician_id", "risk_group"
)
READING_COLUMNS = (
    "patient_id", "timestamp", "heart_rate", "spo2",
    "temperature", "systolic_bp", "diastolic_bp"
)


class TestPatientDataConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for path in (PATIENTS_CSV, READINGS_CSV):
            if not path.is_file():
                raise FileNotFoundError(
                    f"Required CSV not found: {path}. "
                    "Check you placed this file inside the project's tests folder."
                )
        cls.patients = pd.read_csv(PATIENTS_CSV)
        cls.readings = pd.read_csv(READINGS_CSV)

    def test_01_required_columns_exist(self):
        missing_patients = set(PATIENT_COLUMNS) - set(self.patients.columns)
        missing_readings = set(READING_COLUMNS) - set(self.readings.columns)
        self.assertFalse(missing_patients, f"Patient fields missing: {sorted(missing_patients)}")
        self.assertFalse(missing_readings, f"Reading fields missing: {sorted(missing_readings)}")

    def test_02_patient_ids_are_unique_and_well_formed(self):
        ids = self.patients["patient_id"]
        self.assertGreater(len(ids), 0, "No patients found")
        self.assertFalse(ids.isna().any(), "Missing patient IDs")
        self.assertTrue(ids.is_unique, "Duplicate patient IDs")
        self.assertTrue(ids.astype(str).str.fullmatch(r"P\d{3}").all(),
                        "Expected IDs such as P001, P002")

    def test_03_history_values_are_valid(self):
        ages = pd.to_numeric(self.patients["age"], errors="coerce")
        self.assertTrue(ages.notna().all(), "Missing/non-numeric patient age")
        self.assertTrue(ages.between(18, 90).all(), "Age outside synthetic generator range 18-90")
        for field in HISTORY_FLAGS:
            values = pd.to_numeric(self.patients[field], errors="coerce")
            self.assertTrue(values.isin([0, 1]).all(),
                            f"{field} should contain only 0 or 1")

    def test_04_every_patient_has_a_clinician(self):
        ids = self.patients["clinician_id"]
        self.assertFalse(ids.isna().any(), "Missing clinician assignments")
        self.assertTrue(ids.astype(str).str.fullmatch(r"CL\d{3}").all(),
                        "Expected clinician IDs such as CL001")

    def test_05_risk_groups_match_documented_history_rule(self):
        p = self.patients
        scores = (
            (p["age"] >= 65).astype(int)
            + p["diabetic"]
            + p["hypertension"]
            + 2 * p["heart_disease"]
            + p["previous_admission"]
        )
        expected = scores.map(
            lambda score: "High" if score >= 4 else
                          "Medium" if score >= 2 else "Low"
        )
        wrong = p.loc[p["risk_group"] != expected, "patient_id"].tolist()
        self.assertFalse(wrong, f"Risk group does not match patient history: {wrong[:10]}")

    def test_06_all_readings_belong_to_known_patients(self):
        self.assertGreater(len(self.readings), 0, "No readings found")
        known = set(self.patients["patient_id"])
        unknown = set(self.readings["patient_id"].dropna()) - known
        self.assertFalse(unknown, f"Unknown patient IDs: {sorted(unknown)}")
        self.assertFalse(self.readings["patient_id"].isna().any(),
                         "A reading has no patient ID")

    def test_07_every_patient_has_at_least_one_reading(self):
        missing = set(self.patients["patient_id"]) - set(self.readings["patient_id"])
        self.assertFalse(missing, f"Patients without readings: {sorted(missing)}")

    def test_08_reading_timestamps_are_valid_and_unique(self):
        times = pd.to_datetime(self.readings["timestamp"], errors="coerce", utc=True)
        self.assertFalse(times.isna().any(), "Missing or invalid reading timestamps")
        duplicates = self.readings.duplicated(subset=["patient_id", "timestamp"]).sum()
        self.assertEqual(int(duplicates), 0,
                         f"{duplicates} duplicate patient/time pairs in original readings")


if __name__ == "__main__":
    print("SMART VITALS - PATIENT DATA CONSISTENCY TESTS")
    print("Read-only: existing CSV files will NOT be changed.\n")
    unittest.main(verbosity=2)
