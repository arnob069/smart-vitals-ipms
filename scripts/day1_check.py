"""Day 1 preflight: inspect environment and lecturer's demo data (not the full application)."""
from pathlib import Path
import importlib
import sys
import csv

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("numpy", "pandas", "sklearn", "matplotlib", "joblib", "pytest", "jupyter")
REQUIRED = {"patient_id", "risk_level", "diabetic", "heart_rate", "spo2",
            "systolic_bp", "diastolic_bp", "temperature", "glucose", "status"}


def main():
    print("Smart Vitals: Day 1 environment check")
    print("Python:", sys.version.split()[0])
    print("Project:", ROOT)
    all_ok = True
    for module in MODULES:
        try:
            m = importlib.import_module(module)
            print(f"  OK  {module} {getattr(m, '__version__', '(version unavailable)')}")
        except Exception as ex:
            all_ok = False
            print(f"  MISSING {module}: {ex}")
    csvpath = ROOT / "data" / "demo_vitals.csv"
    try:
        with csvpath.open(newline="", encoding="utf-8") as f:
            data = list(csv.DictReader(f))
        missing = REQUIRED - set(data[0])
        assert not missing, f"Missing CSV columns: {sorted(missing)}"
        print("  OK  demo CSV:", len(data), "rows;", len({r['patient_id'] for r in data}), "patients")
        print("  OK  label counts:", {s: sum(r['status'] == s for r in data) for s in ('Normal','Warning','Critical')})
        print("  NOTE: demo CSV is PRACTICE data. Generate new synthetic data for final project.")
    except Exception as ex:
        all_ok = False
        print("  FAIL demo CSV:", ex)
    if all_ok:
        print("DAY 1 PREFLIGHT: PASS (setup and demo structure only; application NOT tested)")
    else:
        print("DAY 1 PREFLIGHT: FAIL; fix issues listed above")
    return 0 if all_ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
