import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.database import get_connection


security = HTTPBasic()


def hash_password(password: str) -> str:
    """Create a salted bcrypt hash for a demonstration password."""
    password_bytes = password.encode("utf-8")

    if not password_bytes:
        raise ValueError("Password cannot be empty")

    if len(password_bytes) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes")

    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against a stored bcrypt hash."""
    password_bytes = password.encode("utf-8")

    if not password_bytes or len(password_bytes) > 72:
        return False

    try:
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except (ValueError, TypeError, UnicodeError):
        return False


def authenticate_clinician(
    credentials: HTTPBasicCredentials = Depends(security),
) -> str:
    """Return the clinician ID when the supplied credentials are valid."""
    connection = get_connection()

    try:
        row = connection.execute(
            "SELECT clinician_id, password_hash FROM clinicians WHERE clinician_id = ?",
            (credentials.username,),
        ).fetchone()
    finally:
        connection.close()

    if row is None or not verify_password(credentials.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid clinician ID or password",
            headers={"WWW-Authenticate": "Basic"},
        )

    return row["clinician_id"]