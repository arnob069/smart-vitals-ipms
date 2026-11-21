"""Local demonstration dashboard for synthetic Smart Vitals data."""

import os
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st


API_URL = os.environ.get("SMART_VITALS_API_URL", "http://127.0.0.1:8000")


def arrival_table(events):
    """Put arrival status first so delayed items are visible in wide tables."""
    table = pd.DataFrame(events)
    status = table.pop("arrival_status").map({
        "within_window": "On time",
        "delayed": "Delayed",
        "unknown": "Unknown",
    }).fillna("Unknown")
    table.insert(0, "Arrival status", status)
    return table


def api_request(method, path, clinician_id, password, payload=None):
    """Request data from the local API using clinician credentials."""
    try:
        response = requests.request(
            method,
            f"{API_URL}{path}",
            auth=(clinician_id, password),
            json=payload,
            timeout=10,
        )
    except requests.RequestException:
        return None, "Could not connect to the local API. Check that FastAPI is running."

    if response.status_code == 401:
        return None, "Clinician ID or password was not accepted."

    if response.status_code == 404:
        return None, "The requested patient or alert could not be found."

    if response.status_code != 200:
        return None, f"The API returned HTTP {response.status_code}."

    try:
        return response.json(), None
    except ValueError:
        return None, "The API returned an unreadable response."


def api_get(path, clinician_id, password):
    """Read data from the local API."""
    return api_request("GET", path, clinician_id, password)


st.set_page_config(page_title="Smart Vitals", layout="wide")

st.title("Smart Vitals")
st.caption("Local demonstration using synthetic patient data")

if "credentials" not in st.session_state:
    st.session_state.credentials = None

if st.session_state.credentials is None:
    st.subheader("Clinician sign in")

    with st.form("login"):
        clinician_id = st.text_input("Clinician ID")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")

    if submitted:
        clinician_id = clinician_id.strip().upper()

        if not clinician_id or not password:
            st.error("Enter your clinician ID and password.")
        else:
            _, error = api_get("/clinician/patients", clinician_id, password)

            if error:
                st.error(error)
            else:
                st.session_state.credentials = (clinician_id, password)
                st.rerun()

    st.stop()

clinician_id, password = st.session_state.credentials

with st.sidebar:
    st.write(f"Signed in as **{clinician_id}**")

    if st.button("Sign out"):
        st.session_state.credentials = None
        st.session_state.pop("acknowledgement_message", None)
        st.rerun()

    st.caption("Demonstration only. Do not use real patient data.")

patients_data, patients_error = api_get(
    "/clinician/patients", clinician_id, password
)
alerts_data, alerts_error = api_get(
    "/clinician/alerts", clinician_id, password
)
quality_data, quality_error = api_get(
    "/clinician/data-quality", clinician_id, password
)
reading_quality, reading_quality_error = api_get(
    "/clinician/reading-quality", clinician_id, password
)
incomplete_data, incomplete_error = api_get(
    "/clinician/incomplete-events", clinician_id, password
)

if patients_error:
    st.error(patients_error)
    st.stop()

if alerts_error:
    st.error(alerts_error)
    st.stop()

patients = patients_data["patients"]
alerts = alerts_data["alerts"]

left, right = st.columns(2)
left.metric("Assigned patients", len(patients))
right.metric(
    "Open complete-reading alerts",
    sum(alert["status"] == "open" for alert in alerts),
)

st.subheader("Data-quality issues from the feed")
st.caption(
    "These feed review items need attention. Some readings may not have "
    "been assessed by the model. This section does not replace alerts."
)

if quality_error:
    st.error(
        "Data-quality issues could not be loaded. "
        f"Do not assume there are none. {quality_error}"
    )
else:
    issues = quality_data["issues"]

    if issues:
        st.warning(
            f"{len(issues)} feed data-quality issue(s) need review "
            "for your assigned patients."
        )
        st.dataframe(
            pd.DataFrame(issues),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info(
            "No feed data-quality issues are currently listed "
            "for your assigned patients."
        )

st.subheader("Data-quality review for accepted readings")
st.caption(
    "Review flags mark unusual values or delayed arrivals. They remain visible "
    "regardless of the model prediction. An unusual value needs investigation "
    "and does not confirm a sensor fault."
)
if reading_quality_error:
    st.error(f"Accepted-reading review could not be loaded. {reading_quality_error}")
elif reading_quality["issues"]:
    st.dataframe(arrival_table(reading_quality["issues"]), hide_index=True, width="stretch")
else:
    st.info("No accepted readings currently match the demonstration review rules.")

st.subheader("Stored incomplete events")
st.caption(
    "These events have missing data and have not received a full-model "
    "prediction. Only SpO2 may be checked against a configured "
    "demonstration threshold; other available vital signs are not assessed "
    "by this check. An SpO2 result at or above the threshold does not "
    "mean the event is safe. Any SpO2 alert is a separate rule-based "
    "demonstration alert."
)

if incomplete_error:
    st.error(
        "Stored incomplete events could not be loaded. "
        f"Do not assume there are none. {incomplete_error}"
    )
else:
    incomplete_events = incomplete_data["events"]

    if incomplete_events:
        open_rule_alerts = {
            event["event_id"]: event["patient_id"]
            for event in incomplete_events
            if event["rule_alert_status"] == "open"
        }

        if open_rule_alerts:
            st.warning(
                f"{len(open_rule_alerts)} open rule-based SpO2 alert(s) "
                "are listed for incomplete events."
            )
        else:
            st.info(
                "No open rule-based SpO2 alerts are listed for these "
                "incomplete events."
            )

        st.dataframe(
            arrival_table(incomplete_events),
            hide_index=True,
            width="stretch",
        )

        if open_rule_alerts:
            selected_rule_alert = st.selectbox(
                "Select an open rule-based SpO2 alert",
                options=list(open_rule_alerts),
                format_func=lambda event_id: f"{open_rule_alerts[event_id]} - {event_id}",
            )
            if st.button("Acknowledge rule-based alert"):
                _, error = api_request(
                    "POST",
                    f"/clinician/incomplete-events/{quote(selected_rule_alert, safe='')}/acknowledge",
                    clinician_id,
                    password,
                )
                if error:
                    st.error(error)
                else:
                    st.session_state.acknowledgement_message = (
                        f"Rule-based alert {selected_rule_alert} was acknowledged."
                    )
                    st.rerun()
    else:
        st.info(
            "No stored incomplete events are currently listed "
            "for your assigned patients."
        )

st.subheader("Complete-reading alerts")

if "acknowledgement_message" in st.session_state:
    st.success(st.session_state.pop("acknowledgement_message"))

if alerts:
    st.caption(
        "Delayed alerts are retained for review. Arrival status compares the "
        "measurement time with the first receipt time."
    )
    st.dataframe(arrival_table(alerts), hide_index=True, width="stretch")
else:
    st.info("No complete-reading alerts are available for this clinician.")

open_alerts = [alert for alert in alerts if alert["status"] == "open"]

if open_alerts:
    st.caption(
        "Acknowledging an alert marks it as seen. It does not record treatment."
    )

    alert_options = {
        alert["event_id"]: alert
        for alert in open_alerts
    }

    selected_alert = st.selectbox(
        "Select an open complete-reading alert",
        options=list(alert_options),
        format_func=lambda event_id: (
            f"{alert_options[event_id]['patient_id']} - {event_id}"
        ),
    )

    if st.button("Acknowledge alert"):
        _, error = api_request(
            "POST",
            f"/clinician/alerts/{selected_alert}/acknowledge",
            clinician_id,
            password,
        )

        if error:
            st.error(error)
        else:
            st.session_state.acknowledgement_message = (
                f"Alert {selected_alert} was acknowledged."
            )
            st.rerun()
else:
    st.info("There are no open complete-reading alerts to acknowledge.")

st.subheader("Patient history")

if not patients:
    st.info("No patients are assigned to this clinician.")
    st.stop()

patient_ids = [patient["patient_id"] for patient in patients]
selected_patient = st.selectbox("Select a patient", patient_ids)

threshold_path = f"/clinician/patients/{selected_patient}/thresholds"
threshold_data, threshold_error = api_get(
    threshold_path,
    clinician_id,
    password,
)

st.subheader("SpO2 alert threshold")
st.caption(
    "Synthetic-data demonstration only. A new complete reading below "
    "the saved minimum creates an alert. A stored incomplete event with "
    "valid SpO2 can produce a separate rule alert. Model Critical alerts remain active."
)

if threshold_error:
    st.error(threshold_error)
else:
    current_threshold = threshold_data["spo2_min"]

    if current_threshold is None:
        st.info(f"No SpO2 minimum is configured for {selected_patient}.")
    else:
        st.write(
            f"Current SpO2 minimum for {selected_patient}: "
            f"**{current_threshold:g}%**"
        )

    with st.form(f"threshold_form_{selected_patient}"):
        new_threshold = st.number_input(
            "Minimum SpO2 (%)",
            min_value=0.0,
            max_value=100.0,
            value=float(current_threshold) if current_threshold is not None else None,
            step=1.0,
            format="%.1f",
            placeholder="Enter a test threshold",
            key=f"threshold_input_{selected_patient}",
        )
        save_threshold = st.form_submit_button("Save threshold")

    if save_threshold:
        if new_threshold is None:
            st.error("Enter a threshold before saving.")
        else:
            _, error = api_request(
                "PUT",
                threshold_path,
                clinician_id,
                password,
                {"spo2_min": new_threshold},
            )

            if error:
                st.error(error)
            else:
                st.success(
                    f"Saved the SpO2 minimum for {selected_patient}: "
                    f"{new_threshold:g}%."
                )

history_data, history_error = api_get(
    f"/clinician/patients/{selected_patient}/history",
    clinician_id,
    password,
)

if history_error:
    st.error(history_error)
    st.stop()

readings = history_data["readings"]

if not readings:
    st.info("No stored readings are available for this patient.")
else:
    history = arrival_table(readings)
    st.dataframe(history, hide_index=True, width="stretch")

    chart_data = history.copy()
    chart_data["timestamp"] = pd.to_datetime(
        chart_data["timestamp"], format="ISO8601", utc=True, errors="coerce"
    )
    chart_data = chart_data.dropna(subset=["timestamp"])

    if not chart_data.empty:
        st.subheader("Vital-sign measurements")
        st.caption(
            "Each point is a stored measurement. Gaps between points "
            "do not contain inferred readings. Times are in UTC."
        )

        vital = st.selectbox(
            "Select a vital sign",
            [
                "heart_rate",
                "spo2",
                "systolic_bp",
                "diastolic_bp",
                "temperature",
                "glucose",
            ],
        )

        points = chart_data.dropna(subset=[vital])

        if not points.empty:
            st.scatter_chart(points, x="timestamp", y=vital)
        else:
            st.info("No values are available for this vital sign.")