import pytest
from pydantic import ValidationError

from app.main import IncomingReading


def make_reading(**changes):
    values = {
        "event_id": "EVENT-001",
        "patient_id": "P001",
        "timestamp": "2026-11-09T12:00:00Z",
        "heart_rate": 70,
        "spo2": 96,
        "systolic_bp": 109,
        "diastolic_bp": 72,
        "temperature": 37.2,
        "glucose": None,
    }
    values.update(changes)
    return IncomingReading(**values)


def test_identifier_spaces_are_removed():
    reading = make_reading(
        event_id="  EVENT-001  ",
        patient_id="  P001  ",
    )

    assert reading.event_id == "EVENT-001"
    assert reading.patient_id == "P001"


@pytest.mark.parametrize("field", ["event_id", "patient_id"])
def test_whitespace_only_identifier_is_rejected(field):
    with pytest.raises(ValidationError):
        make_reading(**{field: "   "})