import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "clinician_patients_test.db",
    )
    database.initialize_database()

    connection = database.get_connection()
    try:
        with connection:
            connection.executemany(
                "INSERT INTO clinicians (clinician_id, password_hash) VALUES (?, ?)",
                [
                    ("CL001", hash_password("password-one")),
                    ("CL003", hash_password("password-three")),
                ],
            )

            connection.executemany(
                """
                INSERT INTO patients (
                    patient_id, age, diabetic, hypertension, heart_disease,
                    previous_admission, clinician_id, risk_group
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    ("P001", 50, 0, 0, 0, 0, "CL003", "Low"),
                    ("P002", 60, 0, 0, 0, 0, "CL001", "Medium"),
                ],
            )
    finally:
        connection.close()

    with TestClient(app) as test_client:
        yield test_client


def test_patient_list_requires_authentication(client):
    response = client.get("/clinician/patients")

    assert response.status_code == 401


def test_patient_list_rejects_wrong_password(client):
    response = client.get(
        "/clinician/patients",
        auth=("CL003", "wrong-password"),
    )

    assert response.status_code == 401


def test_clinician_sees_only_assigned_patients(client):
    response = client.get(
        "/clinician/patients",
        auth=("CL003", "password-three"),
    )

    assert response.status_code == 200
    patient_ids = [patient["patient_id"] for patient in response.json()["patients"]]
    assert patient_ids == ["P001"]


def test_other_clinician_sees_their_own_patients(client):
    response = client.get(
        "/clinician/patients",
        auth=("CL001", "password-one"),
    )

    assert response.status_code == 200
    patient_ids = [patient["patient_id"] for patient in response.json()["patients"]]
    assert patient_ids == ["P002"]