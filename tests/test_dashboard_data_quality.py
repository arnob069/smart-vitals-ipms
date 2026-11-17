from pathlib import Path

import requests
from streamlit.testing.v1 import AppTest


DASHBOARD_PATH = (
    Path(__file__).resolve().parent.parent / "dashboard" / "app.py"
)


class FakeResponse:
    """Simulated API response for this dashboard test."""

    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body

    def json(self):
        return self.body


def test_dashboard_warns_when_review_list_is_unavailable(monkeypatch):
    """A review-list error must not be displayed as 'no issues'."""

    def fake_request(method, url, **kwargs):
        if url.endswith("/clinician/patients"):
            return FakeResponse(200, {"patients": []})

        if url.endswith("/clinician/alerts"):
            return FakeResponse(200, {"alerts": []})

        if url.endswith("/clinician/data-quality"):
            return FakeResponse(
                503,
                {"detail": "Data-quality review list is unavailable"},
            )

        raise AssertionError(f"Unexpected API request: {url}")

    monkeypatch.setattr(requests, "request", fake_request)

    dashboard = AppTest.from_file(str(DASHBOARD_PATH))
    dashboard.run(timeout=30)

    dashboard.text_input[0].set_value("CL003")
    dashboard.text_input[1].set_value("test-only-password")
    dashboard.button[0].click().run(timeout=30)

    errors = [item.value for item in dashboard.error]
    messages = [item.value for item in dashboard.info]

    assert any(
        "Data-quality issues could not be loaded" in message
        for message in errors
    )

    assert not any(
        "No data-quality issues are currently listed" in message
        for message in messages
    )