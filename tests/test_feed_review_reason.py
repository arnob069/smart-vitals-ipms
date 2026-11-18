import io
import json
from urllib.error import HTTPError

import simulator.live_feed as feed


def make_error(body):
    """Create a simulated HTTP 422 response."""
    return HTTPError(
        url=feed.API_URL,
        code=422,
        msg="Unprocessable Content",
        hdrs=None,
        fp=io.BytesIO(body),
    )


def test_missing_heart_rate_has_clear_reason():
    body = {
        "detail": [
            {
                "type": "missing",
                "loc": ["body", "heart_rate"],
                "msg": "Field required",
                "input": {"spo2": 85},
            }
        ]
    }

    error = make_error(json.dumps(body).encode("utf-8"))

    reason = feed.validation_reason(error)

    assert "422" in reason
    assert "heart_rate" in reason
    assert "85" not in reason


def test_missing_diabetic_glucose_has_clear_reason():
    body = {
        "detail": "Glucose is required for a diabetic patient"
    }

    error = make_error(json.dumps(body).encode("utf-8"))

    reason = feed.validation_reason(error)

    assert "422" in reason
    assert "glucose" in reason.lower()


def test_unreadable_response_uses_generic_reason():
    error = make_error(b"not-json")

    reason = feed.validation_reason(error)

    assert reason == "HTTP 422: reading rejected"


def test_unrecognised_response_uses_generic_reason():
    body = {"detail": {"unexpected": "format"}}

    error = make_error(json.dumps(body).encode("utf-8"))

    reason = feed.validation_reason(error)

    assert reason == "HTTP 422: reading rejected"
def test_invalid_measurement_reason_omits_value():
    error = make_error(json.dumps({
        "detail": [
            {"type": "less_than_equal", "loc": ["body", "spo2"], "input": 123},
            {"type": "finite_number", "loc": ["body", "temperature"]},
            {"type": "float_parsing", "loc": ["body", "unrecognised"]},
            {"type": {}, "loc": ["body", "heart_rate"]},
        ],
    }).encode("utf-8"))

    assert feed.validation_reason(error) == (
        "HTTP 422: invalid measurement or timestamp field(s): spo2, temperature"
    )
