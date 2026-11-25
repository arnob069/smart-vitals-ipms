"""Local demonstration dashboard for synthetic Smart Vitals data."""

import os
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st

from dashboard import presentation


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


def sign_in():
    with st.container(key="login_layout"):
        brand_column, form_column = st.columns([1.25, 1], gap="small", vertical_alignment="center")
        with brand_column:
            presentation.sign_in_intro()
        with form_column, st.container(key="login_card"):
            st.subheader("Clinician sign in", anchor=False)
            st.caption("Enter your demonstration account details.")
            with st.form("login", border=False):
                clinician_id = st.text_input("Clinician ID", key="login_id", placeholder="e.g. CL001")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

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
            st.caption(presentation.PROTOTYPE_LABEL)


NAV_ICONS = {
    "Overview": "home",
    "Patient details": "groups",
    "Alert centre": "notifications",
    "Data quality": "fact_check",
}


def navigation(clinician_id):
    with st.sidebar:
        st.html(presentation.BRAND)
        st.html('<p class="sv-nav-label">Clinician workspace</p>')
        view = st.radio(
            "Clinician navigation",
            list(NAV_ICONS),
            key="clinician_view",
            label_visibility="collapsed",
            width="stretch",
            format_func=lambda page: f":material/{NAV_ICONS[page]}: {page}",
        )
        with st.container(key="sidebar_account"):
            presentation.sidebar_identity(clinician_id)
            if st.button("Sign out", icon=":material/logout:", width="stretch"):
                for key in (
                    "credentials", "acknowledgement_message", "clinician_view",
                    "current_patient", "patient_selector", "preview_patient",
                ):
                    st.session_state.pop(key, None)
                st.rerun()
            st.html(f'<p class="sv-sidebar-note">{presentation.PROTOTYPE_LABEL}</p>')
    return view


def show_acknowledgement():
    message = st.session_state.pop("acknowledgement_message", None)
    if message:
        st.success(message)


def acknowledge(path, event_id, label, clinician_id, password):
    _, error = api_request("POST", path, clinician_id, password)
    if error:
        st.error(error)
        return
    st.session_state.acknowledgement_message = f"{label} {event_id} was acknowledged."
    st.rerun()


def rule_alert_controls(events, clinician_id, password):
    open_alerts = {event["event_id"]: event for event in events if event["rule_alert_status"] == "open"}
    if not open_alerts:
        st.info("No open rule-based SpO2 alerts are listed for these incomplete events.")
        return

    st.warning(f"{len(open_alerts)} open rule-based SpO2 alert(s) are listed for incomplete events.")
    selected = st.selectbox(
        "Select an open rule-based SpO2 alert",
        options=list(open_alerts),
        format_func=lambda event_id: f"{open_alerts[event_id]['patient_id']} - {event_id}",
        key="selected_rule_alert",
    )
    presentation.selected_alert_detail(open_alerts[selected], rule_based=True)
    if st.button("Acknowledge rule-based alert", icon=":material/done:", type="primary"):
        acknowledge(
            f"/clinician/incomplete-events/{quote(selected, safe='')}/acknowledge",
            selected, "Rule-based alert", clinician_id, password,
        )


def incomplete_table(events):
    presentation.table(
        arrival_table(events),
        ("patient_id", "Arrival status", "missing_fields", "spo2_assessment",
         "rule_alert_status", "spo2_value", "spo2_min_at_alert", "timestamp", "received_at"),
        key="incomplete_records",
    )


def data_quality_view(clinician_id, password):
    quality_data, quality_error = api_get("/clinician/data-quality", clinician_id, password)
    reading_quality, reading_quality_error = api_get("/clinician/reading-quality", clinician_id, password)
    incomplete_data, incomplete_error = api_get("/clinician/incomplete-events", clinician_id, password)
    presentation.page_heading("Data quality", "Review invalid submissions, unusual measurements and delayed arrivals.")
    show_acknowledgement()

    with st.container(key="sv_panel_feed_review"):
        presentation.panel_heading("Data-quality issues from the feed", "rule")
        st.caption(
            "These feed review items need attention. Some readings may not have "
            "been assessed by the model. This section does not replace alerts."
        )
        if quality_error:
            st.error(
                "Data-quality issues could not be loaded. "
                f"Do not assume there are none. {quality_error}"
            )
        elif quality_data["issues"]:
            issues = quality_data["issues"]
            st.warning(f"{len(issues)} feed data-quality issue(s) need review for your assigned patients.")
            frame = pd.DataFrame(issues).rename(columns={"timestamp": "Submitted timestamp"})
            presentation.table(frame, ("patient_id", "reason", "Submitted timestamp"), key="feed_records")
        else:
            st.info("No feed data-quality issues are currently listed for your assigned patients.")

    with st.container(key="sv_panel_reading_review"):
        presentation.panel_heading("Data-quality review for accepted readings", "monitor_heart")
        st.caption(
            "Review flags mark unusual values or delayed arrivals. They remain visible "
            "regardless of the model prediction. An unusual value needs investigation "
            "and does not confirm a sensor fault."
        )
        if reading_quality_error:
            st.error(f"Accepted-reading review could not be loaded. {reading_quality_error}")
        elif reading_quality["issues"]:
            flags = reading_quality["issues"]
            presentation.table(
                arrival_table(flags),
                ("patient_id", "Arrival status", "field", "value", "reason",
                 "reading_status", "timestamp", "received_at", "receipt_delay_seconds"),
                key="accepted_review_records",
                height=min(242, 36 * (len(flags) + 1)),
            )
        else:
            st.info("No accepted readings currently match the demonstration review rules.")

    with st.container(key="sv_panel_incomplete_events"):
        presentation.panel_heading("Stored incomplete events", "assignment_late")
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
        elif incomplete_data["events"]:
            events = incomplete_data["events"]
            incomplete_table(events)
            rule_alert_controls(events, clinician_id, password)
        else:
            st.info("No stored incomplete events are currently listed for your assigned patients.")


def complete_alerts_view(alerts, clinician_id, password):
    if alerts:
        st.caption("Arrival status compares measurement time with first receipt. Delayed alerts remain available.")
        presentation.table(
            arrival_table(alerts),
            ("patient_id", "prediction", "Arrival status", "status", "alert_reason",
             "timestamp", "received_at", "heart_rate", "spo2"),
            key="complete_alert_records",
        )
    else:
        st.info("No complete-reading alerts are available for this clinician.")

    open_alerts = {
        alert["event_id"]: alert
        for alert in sorted(alerts, key=lambda alert: alert.get("prediction") != "Critical")
        if alert["status"] == "open"
    }
    if not open_alerts:
        st.info("There are no open complete-reading alerts to acknowledge.")
        return

    selected = st.selectbox(
        "Select an open complete-reading alert",
        options=list(open_alerts),
        format_func=lambda event_id: f"{open_alerts[event_id]['patient_id']} - {event_id}",
        key="selected_complete_alert",
    )
    presentation.selected_alert_detail(open_alerts[selected])
    if st.button("Acknowledge alert", icon=":material/done:", type="primary"):
        acknowledge(
            f"/clinician/alerts/{quote(selected, safe='')}/acknowledge",
            selected, "Alert", clinician_id, password,
        )


def alerts_view(clinician_id, password):
    alerts_data, alerts_error = api_get("/clinician/alerts", clinician_id, password)
    incomplete_data, incomplete_error = api_get("/clinician/incomplete-events", clinician_id, password)
    presentation.page_heading("Alert centre", "Review alerts and mark them as seen. Acknowledgement does not record treatment.")
    show_acknowledgement()

    with st.container(key="sv_panel_complete_alerts"):
        presentation.panel_heading("Complete-reading alerts", "notifications_active")
        if alerts_error:
            st.error(f"Complete-reading alerts could not be loaded. {alerts_error}")
        else:
            complete_alerts_view(alerts_data["alerts"], clinician_id, password)

    with st.container(key="sv_panel_rule_alerts"):
        presentation.panel_heading("Incomplete-event rule alerts", "rule")
        st.caption("These alerts come from the demonstration SpO2 rule. Incomplete events skip the full model.")
        if incomplete_error:
            st.error(f"Incomplete-event rule alerts could not be loaded. {incomplete_error}")
        else:
            events = [event for event in incomplete_data["events"] if event["rule_alert_status"] is not None]
            if events:
                incomplete_table(events)
                rule_alert_controls(events, clinician_id, password)
            else:
                st.info("No incomplete-event rule alerts are listed for your assigned patients.")


def threshold_panel(patient_id, clinician_id, password):
    path = f"/clinician/patients/{quote(patient_id, safe='')}/thresholds"
    threshold_data, error = api_get(path, clinician_id, password)
    presentation.panel_heading("SpO2 alert threshold", "tune")
    st.caption(
        "Demonstration only. Complete readings below the saved minimum can create alerts. "
        "Incomplete events use a separate SpO2 rule. Model Critical alerts remain active."
    )
    if error:
        st.error(f"Threshold unavailable. {error}")
        return

    current_threshold = threshold_data["spo2_min"]
    threshold_status = st.empty()

    with st.form(f"threshold_form_{patient_id}", border=False):
        new_threshold = st.number_input(
            "Minimum SpO2 (%)", min_value=0.0, max_value=100.0,
            value=float(current_threshold) if current_threshold is not None else None,
            step=1.0, format="%.1f", placeholder="Enter a test threshold",
            key=f"threshold_input_{patient_id}",
        )
        save_threshold = st.form_submit_button("Save threshold", icon=":material/save:", type="primary")

    if save_threshold:
        if new_threshold is None:
            st.error("Enter a threshold before saving.")
        else:
            saved, error = api_request("PUT", path, clinician_id, password, {"spo2_min": new_threshold})
            if error:
                st.error(error)
            else:
                current_threshold = saved["spo2_min"]
                st.success(f"Saved the SpO2 minimum for {patient_id}: {current_threshold:g}%.")

    if current_threshold is None:
        threshold_status.info(f"No SpO2 minimum is configured for {patient_id}.")
    else:
        threshold_status.metric(f"Current SpO2 minimum for {patient_id}", f"{current_threshold:g}%", border=True)


def patient_view(patients, clinician_id, password):
    presentation.page_heading("Patient details", "Review a patient's stored measurements and demonstration SpO2 minimum.")
    if not patients:
        st.info("No patients are assigned to this clinician.")
        return

    patient_by_id = {patient["patient_id"]: patient for patient in patients}
    patient_ids = list(patient_by_id)
    previous_patient = st.session_state.get("current_patient")
    index = patient_ids.index(previous_patient) if previous_patient in patient_ids else 0
    with st.container(key="sv_panel_patient_profile"):
        selected = st.selectbox(
            "Select a patient", patient_ids, index=index, key="patient_selector", width=260,
        )
        st.session_state.current_patient = selected
        history_data, history_error = api_get(
            f"/clinician/patients/{quote(selected, safe='')}/history", clinician_id, password,
        )
        readings = history_data["readings"] if history_data is not None else []
        presentation.patient_summary(patient_by_id[selected], readings[-1] if readings else None, history_error is not None)

    chart_column, threshold_column = st.columns([1.75, 1], gap="medium")
    with chart_column, st.container(key="sv_panel_patient_trends"):
        presentation.panel_heading("Vital-sign measurements", "monitoring")
        st.caption("Each point is a stored measurement. Gaps are retained. Times are in UTC.")
        if history_error:
            st.error(f"Patient history could not be loaded. {history_error}")
        elif readings:
            vital = st.selectbox(
                "Select a vital sign", list(presentation.VITALS),
                format_func=lambda field: presentation.VITALS[field][0], key="patient_vital", width=260,
            )
            presentation.vital_chart(readings, vital, height=255)
        else:
            st.info("No stored readings are available for this patient.")

    with threshold_column, st.container(key="sv_panel_threshold"):
        threshold_panel(selected, clinician_id, password)

    if readings:
        with st.container(key="sv_panel_patient_history"):
            presentation.panel_heading("Patient history", "history")
            st.caption("Blank cells indicate unavailable or not applicable values.")
            presentation.table(
                arrival_table(readings),
                ("timestamp", "prediction", "Arrival status", "heart_rate", "spo2",
                 "systolic_bp", "diastolic_bp", "temperature", "glucose", "alert_status"),
                key="patient_history_records",
            )


def overview_view(patients, clinician_id, password):
    alerts, _ = api_get("/clinician/alerts", clinician_id, password)
    incomplete, _ = api_get("/clinician/incomplete-events", clinician_id, password)
    review, _ = api_get("/clinician/reading-quality", clinician_id, password)
    feed, _ = api_get("/clinician/data-quality", clinician_id, password)
    events = incomplete["events"] if incomplete is not None else None
    flags = review["issues"] if review is not None else None
    issues = feed["issues"] if feed is not None else None
    open_alerts = alerts["alerts"] if alerts is not None else None

    presentation.overview_header(patients, open_alerts, events, flags, issues)
    patient_column, trend_column = st.columns([1.65, 1], gap="medium")
    with patient_column:
        presentation.assigned_patients(patients)
    with trend_column, st.container(key="overview_trends"):
        selected = presentation.trend_patient(patients)
        if selected is not None:
            history, error = api_get(
                f"/clinician/patients/{quote(selected, safe='')}/history", clinician_id, password,
            )
            if error:
                st.error(error)
            else:
                readings = history["readings"]
                if readings:
                    presentation.vital_chart(readings, "spo2", height=200)
                    presentation.latest_preview(readings[-1])
                else:
                    st.info("No stored complete readings are available for this patient.")
    presentation.overview_activity(open_alerts, events, flags, issues)


signed_in = st.session_state.get("credentials") is not None
st.set_page_config(
    page_title="Smart Vitals", layout="wide",
    initial_sidebar_state="expanded" if signed_in else "collapsed",
)
st.html(Path(__file__).with_name("smart_vitals.css"))

if not signed_in:
    sign_in()
    st.stop()

clinician_id, password = st.session_state.credentials
view = navigation(clinician_id)
patients_data, patients_error = api_get("/clinician/patients", clinician_id, password)
if patients_error:
    st.error(patients_error)
    st.stop()

patients = patients_data["patients"]
if view == "Overview":
    overview_view(patients, clinician_id, password)
elif view == "Patient details":
    patient_view(patients, clinician_id, password)
elif view == "Alert centre":
    alerts_view(clinician_id, password)
else:
    data_quality_view(clinician_id, password)
