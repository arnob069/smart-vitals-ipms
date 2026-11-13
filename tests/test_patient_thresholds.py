import sqlite3

import pytest

import app.database as database


@pytest.fixture
def threshold_database(tmp_path, monkeypatch):
    """Create an isolated database without changing the live application data."""
    database_path = tmp_path / "threshold_test.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)

    database.initialize_database()

    connection = database.get_connection()
    connection.execute(
        """
        INSERT INTO patients (
            patient_id, age, diabetic, hypertension, heart_disease,
            previous_admission, clinician_id, risk_group
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ("P001", 50, 0, 0, 0, 0, "CL003", "Low"),
    )
    connection.commit()

    yield connection

    connection.close()


def test_threshold_is_saved_for_patient(threshold_database):
    threshold_database.execute(
        "INSERT INTO patient_thresholds (patient_id, spo2_min) VALUES (?, ?)",
        ("P001", 90),
    )
    threshold_database.commit()

    row = threshold_database.execute(
        "SELECT spo2_min FROM patient_thresholds WHERE patient_id = ?",
        ("P001",),
    ).fetchone()

    assert row["spo2_min"] == 90


@pytest.mark.parametrize("invalid_threshold", [-1, 101])
def test_threshold_rejects_values_outside_spo2_range(
    threshold_database, invalid_threshold
):
    with pytest.raises(sqlite3.IntegrityError):
        threshold_database.execute(
            "INSERT INTO patient_thresholds (patient_id, spo2_min) VALUES (?, ?)",
            ("P001", invalid_threshold),
        )


def test_threshold_rejects_unknown_patient(threshold_database):
    with pytest.raises(sqlite3.IntegrityError):
        threshold_database.execute(
            "INSERT INTO patient_thresholds (patient_id, spo2_min) VALUES (?, ?)",
            ("UNKNOWN", 90),
        )