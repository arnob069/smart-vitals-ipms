from getpass import getpass

from app.auth import hash_password
from app.database import get_connection


def reset_password():
    clinician_id = input("Clinician ID: ").strip().upper()

    connection = get_connection()

    try:
        account = connection.execute(
            "SELECT 1 FROM clinicians WHERE clinician_id = ?",
            (clinician_id,),
        ).fetchone()

        if account is None:
            print("Clinician account not found.")
            return

        password = getpass("New demonstration password: ")
        confirmation = getpass("Confirm new password: ")

        if password != confirmation:
            print("Passwords did not match. Password was not changed.")
            return

        try:
            password_hash = hash_password(password)
        except ValueError as error:
            print(f"Password not accepted: {error}")
            return

        with connection:
            connection.execute(
                "UPDATE clinicians SET password_hash = ? WHERE clinician_id = ?",
                (password_hash, clinician_id),
            )

        print(f"Demonstration password updated for {clinician_id}.")
    finally:
        connection.close()


if __name__ == "__main__":
    reset_password()