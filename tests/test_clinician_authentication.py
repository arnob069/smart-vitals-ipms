import pytest
from fastapi import HTTPException
from fastapi.security import HTTPBasicCredentials

import app.auth as auth
import app.database as database


@pytest.fixture
def clinician_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "auth_test.db")
    database.initialize_database()

    connection = database.get_connection()
    try:
        with connection:
            connection.execute(
                "INSERT INTO clinicians (clinician_id, password_hash) VALUES (?, ?)",
                ("CL003", auth.hash_password("test-password")),
            )
    finally:
        connection.close()


def test_valid_credentials_return_clinician_id(clinician_database):
    credentials = HTTPBasicCredentials(
        username="CL003",
        password="test-password",
    )

    assert auth.authenticate_clinician(credentials) == "CL003"


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("CL003", "wrong-password"),
        ("UNKNOWN", "test-password"),
    ],
)
def test_invalid_credentials_are_rejected(clinician_database, username, password):
    credentials = HTTPBasicCredentials(
        username=username,
        password=password,
    )

    with pytest.raises(HTTPException) as error:
        auth.authenticate_clinician(credentials)

    assert error.value.status_code == 401
    assert error.value.detail == "Invalid clinician ID or password"