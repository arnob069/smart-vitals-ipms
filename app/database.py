import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "smart_vitals.db"


def get_connection():
    """Open the database and enable relationship checks."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    """Create the project tables if they do not already exist."""
    connection = get_connection()

    try:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS clinicians (
                    clinician_id TEXT PRIMARY KEY,
                    password_hash TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS patients (
                    patient_id TEXT PRIMARY KEY,
                    age INTEGER NOT NULL CHECK (age >= 0),
                    diabetic INTEGER NOT NULL CHECK (diabetic IN (0, 1)),
                    hypertension INTEGER NOT NULL
                        CHECK (hypertension IN (0, 1)),
                    heart_disease INTEGER NOT NULL
                        CHECK (heart_disease IN (0, 1)),
                    previous_admission INTEGER NOT NULL
                        CHECK (previous_admission IN (0, 1)),
                    clinician_id TEXT NOT NULL,
                    risk_group TEXT NOT NULL
                        CHECK (risk_group IN ('Low', 'Medium', 'High'))
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS readings (
                    event_id TEXT PRIMARY KEY,
                    patient_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    received_at TEXT NOT NULL,
                    diabetic INTEGER NOT NULL CHECK (diabetic IN (0, 1)),
                    risk_group TEXT NOT NULL
                        CHECK (risk_group IN ('Low', 'Medium', 'High')),
                    heart_rate REAL NOT NULL CHECK (heart_rate > 0),
                    spo2 REAL NOT NULL CHECK (spo2 BETWEEN 0 AND 100),
                    systolic_bp REAL NOT NULL CHECK (systolic_bp > 0),
                    diastolic_bp REAL NOT NULL CHECK (diastolic_bp > 0),
                    temperature REAL NOT NULL,
                    glucose REAL,
                    prediction TEXT NOT NULL
                        CHECK (prediction IN ('Normal', 'Warning', 'Critical')),
                    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    event_id TEXT PRIMARY KEY,
                    clinician_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL
                        CHECK (status IN ('open', 'acknowledged')),
                    FOREIGN KEY (event_id) REFERENCES readings(event_id)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS patient_thresholds (
                    patient_id TEXT PRIMARY KEY,
                    spo2_min REAL NOT NULL CHECK (spo2_min BETWEEN 0 AND 100),
                    FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS threshold_alert_details (
                    event_id TEXT PRIMARY KEY,
                    spo2_min_at_alert REAL NOT NULL
                        CHECK (spo2_min_at_alert BETWEEN 0 AND 100),
                    FOREIGN KEY (event_id) REFERENCES alerts(event_id)
                )
            """)
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized: {DATABASE_PATH}")