"""Local demonstration dashboard for synthetic Smart Vitals data."""

import pandas as pd
import requests
import streamlit as st


API_URL = "http://127.0.0.1:8000"


def api_get(path, clinician_id, password):
    """Request data from the local API using clinician credentials."""
    try:
        response = requests.get(
            f"{API_URL}{path}",
            auth=(clinician_id, password),
            timeout=10,
        )
    except requests.RequestException:
        return None, "Could not connect to the local API. Check that FastAPI is running."

    if response.status_code == 401:
        return None, "Clinician ID or password was not accepted."

    if response.status_code == 404:
        return None, "The requested patient could not be found."

    if response.status_code != 200:
        return None, f"The API returned HTTP {response.status_code}."

    try:
        return response.json(), None
    except ValueError:
        return None, "The API returned an unreadable response."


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
        st.rerun()

    st.caption("Demonstration only. Do not use real patient data.")

patients_data, patients_error = api_get(
    "/clinician/patients", clinician_id, password
)
alerts_data, alerts_error = api_get(
    "/clinician/alerts", clinician_id, password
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
right.metric("Open alerts", sum(a["status"] == "open" for a in alerts))

st.subheader("Alerts")

if alerts:
    st.dataframe(pd.DataFrame(alerts), hide_index=True, width="stretch")
else:
    st.info("No alerts are available for this clinician.")

st.subheader("Patient history")

if not patients:
    st.info("No patients are assigned to this clinician.")
    st.stop()

patient_ids = [patient["patient_id"] for patient in patients]
selected_patient = st.selectbox("Select a patient", patient_ids)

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
    history = pd.DataFrame(readings)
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