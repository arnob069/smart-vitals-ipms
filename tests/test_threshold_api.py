import pytest
from fastapi.testclient import TestClient

import app.database as database
from app.auth import hash_password
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Use an isolated database with two clinicians and patients."""
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "threshold_api_test.db",
    )
    database.initialize_database()

    connection = database.get_connection()

    try:
        with connection:
            connection.executemany(
                """
                INSERT INTO clinicians (clinician_id, password_hash)
                VALUES (?, ?)
                """,
                [
                    ("CL001", hash_password("test-password-one")),
                    ("CL003", hash_password("test-password-three")),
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


def test_threshold_endpoints_require_authentication(client):
    path = "/clinician/patients/P001/thresholds"

    assert client.get(path).status_code == 401
    assert client.put(path, json={"spo2_min": 90}).status_code == 401


def test_assigned_clinician_can_set_and_read_threshold(client):
    path = "/clinician/patients/P001/thresholds"
    credentials = ("CL003", "test-password-three")

    initial = client.get(path, auth=credentials)
    assert initial.status_code == 200
    assert initial.json()["spo2_min"] is None

    updated = client.put(path, auth=credentials, json={"spo2_min": 90})
    assert updated.status_code == 200
    assert updated.json()["spo2_min"] == 90

    fetched = client.get(path, auth=credentials)
    assert fetched.status_code == 200
    assert fetched.json() == {"patient_id": "P001", "spo2_min": 90}


def test_clinician_cannot_view_or_change_another_patients_threshold(client):
    path = "/clinician/patients/P001/thresholds"
    other_clinician = ("CL001", "test-password-one")

    assert client.get(path, auth=other_clinician).status_code == 404
    assert client.put(
        path,
        auth=other_clinician,
        json={"spo2_min": 90},
    ).status_code == 404


def test_updating_one_patient_does_not_change_another(client):
    p001_path = "/clinician/patients/P001/thresholds"
    p002_path = "/clinician/patients/P002/thresholds"

    p001_auth = ("CL003", "test-password-three")
    p002_auth = ("CL001", "test-password-one")

    assert client.put(
        p002_path, auth=p002_auth, json={"spo2_min": 85}
    ).status_code == 200

    assert client.put(
        p001_path, auth=p001_auth, json={"spo2_min": 90}
    ).status_code == 200

    assert client.put(
        p001_path, auth=p001_auth, json={"spo2_min": 92}
    ).status_code == 200

    assert client.get(p001_path, auth=p001_auth).json()["spo2_min"] == 92
    assert client.get(p002_path, auth=p002_auth).json()["spo2_min"] == 85


@pytest.mark.parametrize("value", [-1, 101])
def test_invalid_threshold_is_rejected(client, value):
    response = client.put(
        "/clinician/patients/P001/thresholds",
        auth=("CL003", "test-password-three"),
        json={"spo2_min": value},
    )

    assert response.status_code == 422