"""Shared credential for local sensor and prediction requests."""

import os
from secrets import compare_digest

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader


ingestion_header = APIKeyHeader(name="X-Ingestion-Key", auto_error=False)


def require_ingestion_key(key: str | None = Security(ingestion_header)):
    expected = os.environ.get("SMART_VITALS_INGESTION_KEY")
    if not expected:
        raise HTTPException(503, "Ingestion credential is not configured")

    if key is None or not compare_digest(key.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(401, "Ingestion credential required or invalid")
