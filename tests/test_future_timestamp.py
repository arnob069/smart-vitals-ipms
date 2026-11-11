from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

import app.main as main


FIXED_RECEIPT_TIME = datetime(2026, 11, 9, 12, 0, tzinfo=timezone.utc)


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return FIXED_RECEIPT_TIME.astimezone(tz)


@pytest.mark.parametrize(
    ("offset", "should_accept"),
    [
        (timedelta(minutes=5), True),
        (timedelta(minutes=5, microseconds=1), False),
    ],
)
def test_future_timestamp_boundary(monkeypatch, offset, should_accept):
    saved_records = []

    monkeypatch.setattr(main, "datetime", FixedDatetime)
    monkeypatch.setattr(
        main,
        "get_patient",
        lambda patient_id: {"diabetic": 0, "risk_group": "Low"},
    )
    monkeypatch.setattr(main, "classify_reading", lambda reading: "Normal")
    monkeypatch.setattr(main, "save_reading", saved_records.append)

    reading = main.IncomingReading(
        event_id="BOUNDARY-TEST",
        patient_id="P001",
        timestamp=FIXED_RECEIPT_TIME + offset,
        heart_rate=70,
        spo2=96,
        systolic_bp=109,
        diastolic_bp=72,
        temperature=37.2,
        glucose=None,
    )

    if should_accept:
        response = main.receive_reading(reading)
        assert response["stored"] is True
        assert len(saved_records) == 1
    else:
        with pytest.raises(HTTPException) as error:
            main.receive_reading(reading)

        assert error.value.status_code == 422
        assert "more than 5 minutes" in error.value.detail
        assert saved_records == []