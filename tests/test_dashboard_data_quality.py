from pathlib import Path

import requests
from streamlit.testing.v1 import AppTest


DASHBOARD_PATH = (
    Path(__file__).resolve().parent.parent / "dashboard" / "app.py"
)


class FakeResponse:
    """Simulated API response for dashboard tests."""

    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body

    def json(self):
        return self.body


def run_dashboard(monkeypatch, quality_response, incomplete_response):
    """Sign in using simulated API responses and return the dashboard."""

    def fake_request(method, url, **kwargs):
        if url.endswith("/clinician/patients"):
            return FakeResponse(200, {"patients": []})

        if url.endswith("/clinician/alerts"):
            return FakeResponse(200, {"alerts": []})

        if url.endswith("/clinician/data-quality"):
            return quality_response

        if url.endswith("/clinician/incomplete-events"):
            return incomplete_response

        raise AssertionError(f"Unexpected API request: {url}")

    monkeypatch.setattr(requests, "request", fake_request)

    dashboard = AppTest.from_file(str(DASHBOARD_PATH))
    dashboard.run(timeout=30)

    dashboard.text_input[0].set_value("CL003")
    dashboard.text_input[1].set_value("test-only-password")
    dashboard.button[0].click().run(timeout=30)

    return dashboard


def test_dashboard_warns_when_feed_review_list_is_unavailable(monkeypatch):
    """A feed-review error must not be shown as an empty issue list."""
    dashboard = run_dashboard(
        monkeypatch,
        quality_response=FakeResponse(
            503,
            {"detail": "Data-quality review list is unavailable"},
        ),
        incomplete_response=FakeResponse(200, {"events": []}),
    )

    errors = [item.value for item in dashboard.error]
    messages = [item.value for item in dashboard.info]

    assert any(
        "Data-quality issues could not be loaded" in message
        for message in errors
    )

    assert not any(
        "No feed data-quality issues are currently listed" in message
        for message in messages
    )


def test_dashboard_warns_when_incomplete_events_are_unavailable(monkeypatch):
    """An endpoint error must not be shown as an empty event list."""
    dashboard = run_dashboard(
        monkeypatch,
        quality_response=FakeResponse(200, {"issues": []}),
        incomplete_response=FakeResponse(
            503,
            {"detail": "Incomplete events are unavailable"},
        ),
    )

    errors = [item.value for item in dashboard.error]
    messages = [item.value for item in dashboard.info]

    assert any(
        "Stored incomplete events could not be loaded" in message
        for message in errors
    )

    assert not any(
        "No stored incomplete events are currently listed" in message
        for message in messages
    )


def test_dashboard_shows_incomplete_event_with_rule_alert(monkeypatch):
    """Display a simulated incomplete event and its separate rule alert."""
    event = {
        "event_id": "DASH-INCOMPLETE-001",
        "patient_id": "P001",
        "timestamp": "2026-11-17T00:00:00+00:00",
        "received_at": "2026-11-17T00:00:01+00:00",
        "missing_fields": ["heart_rate"],
        "spo2_assessment": "below_threshold",
        "rule_alert_status": "open",
        "spo2_value": 89,
        "spo2_min_at_alert": 90,
    }

    dashboard = run_dashboard(
        monkeypatch,
        quality_response=FakeResponse(200, {"issues": []}),
        incomplete_response=FakeResponse(200, {"events": [event]}),
    )

    warnings = [item.value for item in dashboard.warning]
    captions = [item.value for item in dashboard.caption]

    assert any(
        "1 open rule-based SpO2 alert(s)" in message
        for message in warnings
    )

    assert any(
        "have not received a full-model prediction" in caption
        for caption in captions
    )

    assert len(dashboard.dataframe) == 1

    displayed_events = dashboard.dataframe[0].value

    assert displayed_events.iloc[0]["event_id"] == "DASH-INCOMPLETE-001"
    assert displayed_events.iloc[0]["patient_id"] == "P001"
    assert displayed_events.iloc[0]["rule_alert_status"] == "open"