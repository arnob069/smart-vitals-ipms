"""Day 1 foundation smoke tests; do not confuse these with complete IPMS tests."""
from csv import DictReader
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_demo():
    with (ROOT / "data" / "demo_vitals.csv").open(newline="", encoding="utf-8") as f:
        return list(DictReader(f))


def test_lecturer_demo_has_expected_structure():
    rows = read_demo()
    assert len(rows) == 1800
    required = {"patient_id", "risk_level", "diabetic", "heart_rate", "spo2",
                "systolic_bp", "diastolic_bp", "temperature", "glucose", "status"}
    assert required.issubset(rows[0].keys())
    assert len({r["patient_id"] for r in rows}) == 60


def test_lecturer_demo_contains_three_status_labels():
    assert {row["status"] for row in read_demo()} == {"Normal", "Warning", "Critical"}
