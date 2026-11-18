import pytest


@pytest.fixture
def ingestion_headers(monkeypatch):
    key = "synthetic-test-ingestion-key"
    monkeypatch.setenv("SMART_VITALS_INGESTION_KEY", key)
    return {"X-Ingestion-Key": key}
