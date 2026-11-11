from getpass import getpass

from app.auth import hash_password
from app.database import get_connection, initialize_database


def create_clinician():
    initialize_database()

    clinician_id = input("Clinician ID: ").strip().upper()

    if not clinician_id:
        print("Clinician ID cannot be empty.")
        return

    connection = get_connection()

    try:
        assigned = connection.execute(
            "SELECT 1 FROM patients WHERE clinician_id = ? LIMIT 1",
            (clinician_id,),
        ).fetchone()

        if assigned is None:
            print("No patients are assigned to this clinician ID.")
            return

        existing = connection.execute(
            "SELECT 1 FROM clinicians WHERE clinician_id = ?",
            (clinician_id,),
        ).fetchone()

        if existing is not None:
            print("An account for this clinician already exists.")
            return

        password = getpass("Demonstration password: ")
        confirmation = getpass("Confirm password: ")

        if password != confirmation:
            print("Passwords did not match. No account was created.")
            return

        try:
            password_hash = hash_password(password)
        except ValueError as error:
            print(f"Password not accepted: {error}")
            return

        with connection:
            connection.execute(
                """
                INSERT INTO clinicians (clinician_id, password_hash)
                VALUES (?, ?)
                """,
                (clinician_id, password_hash),
            )

        print(f"Demonstration account created for {clinician_id}.")
    finally:
        connection.close()


if __name__ == "__main__":
    create_clinician()