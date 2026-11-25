"""Presentation components for the Smart Vitals clinician workspace."""

from html import escape

import altair as alt
import pandas as pd
import streamlit as st


PROTOTYPE_LABEL = "Educational prototype · Simulated patient data"
BRAND = """
    <div class="sv-brand">
      <span class="sv-brand-mark" aria-hidden="true"><i></i></span>
      <div><strong>Smart Vitals</strong><span>Remote patient monitoring</span></div>
    </div>
"""
PULSE = """
    <div class="sv-pulse-art" aria-hidden="true">
      <div class="sv-orbit"></div>
      <div class="sv-pulse-trace"><i></i></div>
    </div>
"""
RISK_CLASSES = {"Low": "normal", "Medium": "warning", "High": "critical"}
MODEL_CLASSES = {"Normal": "normal", "Warning": "warning", "Critical": "critical"}
ARRIVAL = {"within_window": "On time", "delayed": "Delayed", "unknown": "Unknown"}
SEVERITY_CELL_STYLES = {
    "Normal": "background-color: #dcf3e4; color: #166337",
    "Warning": "background-color: #fff0d6; color: #8c4a00",
    "Critical": "background-color: #fce5e7; color: #a61b26; font-weight: bold",
}
DISPLAY_LABEL_FIELDS = ("status", "alert_status", "rule_alert_status", "spo2_assessment", "reading_status", "kind")
UTC_FIELDS = ("timestamp", "received_at", "created_at", "alert_created_at")
VITALS = {
    "heart_rate": ("Heart rate", "beats/min"),
    "spo2": ("SpO₂", "%"),
    "systolic_bp": ("Systolic pressure", "mmHg"),
    "diastolic_bp": ("Diastolic pressure", "mmHg"),
    "temperature": ("Temperature", "°C"),
    "glucose": ("Blood glucose", "mg/dL"),
}
CONDITIONS = (
    ("diabetic", "Diabetes"),
    ("hypertension", "Hypertension"),
    ("heart_disease", "Heart disease"),
)

TABLE_LABELS = {
    "patient_id": "Patient ID",
    "event_id": "Event ID",
    "timestamp": "Measured (UTC)",
    "received_at": "First receipt (UTC)",
    "created_at": "Alert created (UTC)",
    "alert_created_at": "Alert created (UTC)",
    "prediction": "Model severity",
    "status": "Acknowledgement",
    "alert_status": "Acknowledgement",
    "rule_alert_status": "Rule alert status",
    "alert_reason": "Alert reason",
    "reason": "Review reason",
    "receipt_delay_seconds": "Receipt delay (s)",
    "reading_status": "Reading type",
    "kind": "Flag type",
    "field": "Field",
    "value": "Value",
    "missing_fields": "Missing fields",
    "spo2_assessment": "SpO₂ rule outcome",
    "spo2_value": "SpO₂ (%)",
    "spo2_min_at_alert": "SpO₂ minimum at alert (%)",
    **{field: f"{label} ({unit})" for field, (label, unit) in VITALS.items()},
}


def page_heading(title, description):
    st.html(f"""
        <header class="sv-page-heading">
          <div><h1>{escape(title)}</h1><p>{escape(description)}</p></div>
          <span class="sv-page-label">{PROTOTYPE_LABEL}</span>
        </header>
    """)


def panel_heading(title, icon):
    st.html(f"""
        <header class="sv-section-heading">
          <span class="sv-section-icon sv-teal" aria-hidden="true"><span class="sv-symbol">{icon}</span></span>
          <h2>{escape(title)}</h2>
        </header>
    """)


def condition_text(patient):
    return ", ".join(label for field, label in CONDITIONS if patient.get(field)) or "None recorded"


def badge(value, tone="neutral"):
    return f'<span class="sv-badge sv-{tone}">{escape(value)}</span>'


def model_badge(prediction):
    if prediction in MODEL_CLASSES:
        return badge(f"Model {prediction}", MODEL_CLASSES[prediction])
    return badge("Model unavailable")


def arrival_badge(status):
    return badge(ARRIVAL.get(status, "Unknown"), "blue" if status == "delayed" else "neutral")


def vital_value(reading, field):
    value = reading.get(field)
    if value is None:
        return "Unavailable"
    unit = VITALS[field][1]
    return f"{value:g}{unit}" if unit == "%" else f"{value:g} {unit}"


def measurement_label(reading):
    stamp = pd.to_datetime(reading.get("timestamp"), utc=True, errors="coerce")
    return "Measurement time unavailable" if pd.isna(stamp) else stamp.strftime("%d %b %Y · %H:%M:%S UTC")


def utc_table_value(value):
    stamp = pd.to_datetime(value, utc=True, errors="coerce")
    return value if pd.isna(stamp) else stamp.strftime("%d %b %Y, %H:%M:%S")


def table(frame, first=(), key=None, height="auto"):
    """Label fields and move the key facts left while retaining the full record."""
    columns = [column for column in first if column in frame.columns]
    columns.extend(column for column in frame.columns if column not in columns)
    config = {column: TABLE_LABELS[column] for column in frame.columns if column in TABLE_LABELS}
    for field in ("alert_reason", "reason"):
        if field in frame:
            config[field] = st.column_config.TextColumn(TABLE_LABELS[field], width="large")
    if "missing_fields" in frame:
        config["missing_fields"] = st.column_config.ListColumn("Missing fields", width="medium")

    # Streamlit sends both the raw table and its styled display values. Keep large
    # histories on the raw path instead of duplicating their whole payload.
    data = frame
    if frame.size <= 20_000:
        formatters = {field: utc_table_value for field in UTC_FIELDS if field in frame}
        formatters.update({
            field: lambda value: value.replace("_", " ").capitalize()
            for field in DISPLAY_LABEL_FIELDS if field in frame
        })
        if formatters or "prediction" in frame:
            data = frame.style.format(formatters, na_rep="Unavailable", subset=list(formatters))
            if "prediction" in frame:
                data = data.apply(
                    lambda column: column.map(SEVERITY_CELL_STYLES).fillna(""), subset=["prediction"],
                )

    st.dataframe(
        data, hide_index=True, width="stretch", height=height,
        column_order=columns, column_config=config, key=key,
    )


def sign_in_intro():
    st.html(f"""
        <section class="sv-sign-in-intro">
          {BRAND}
          <div class="sv-sign-in-copy">
            <h1>Remote patient<br>monitoring</h1>
            <p>Review assigned patients, vital-sign trends and alerts in one clinician workspace.</p>
          </div>
          {PULSE}
        </section>
    """)


def sidebar_identity(clinician_id):
    st.html(f"""
        <div class="sv-account">
          <span class="sv-account-icon" aria-hidden="true">CL</span>
          <div><strong>{escape(clinician_id)}</strong><span>Signed-in clinician</span></div>
        </div>
    """)


def stat_card(label, value, detail, tone, icon):
    shown_value = "—" if value is None else str(value)
    return f"""
        <div class="sv-stat sv-stat-{tone}">
          <div class="sv-stat-top">
            <span>{label}</span>
            <span class="sv-stat-icon sv-{tone}" aria-hidden="true"><span class="sv-symbol">{icon}</span></span>
          </div>
          <strong>{shown_value}</strong>
          <span class="sv-stat-detail">{detail}</span>
        </div>
    """


def patient_table(patients):
    if not patients:
        return '<p class="sv-empty">No patients are assigned to this clinician.</p>'

    rows = []
    for patient in patients:
        risk = patient.get("risk_group", "Unknown")
        tone = RISK_CLASSES.get(risk, "neutral")
        rows.append(f"""
            <tr>
              <th scope="row">{escape(patient["patient_id"])}</th>
              <td>{escape(str(patient.get("age", "—")))}</td>
              <td><span class="sv-badge sv-{tone}">{escape(risk)}</span></td>
              <td>{escape(condition_text(patient))}</td>
            </tr>
        """)

    return f"""
        <div class="sv-table-scroll" tabindex="0" role="region" aria-label="Assigned patient table">
          <table class="sv-patient-table" aria-label="Assigned patients">
            <thead><tr>
              <th scope="col">Patient ID</th><th scope="col">Age</th>
              <th scope="col">Risk group</th><th scope="col">Recorded conditions</th>
            </tr></thead>
            <tbody>{"".join(rows)}</tbody>
          </table>
        </div>
    """


def recent_alerts(alerts):
    if alerts is None:
        return '<p class="sv-empty">Complete-reading alerts could not be loaded.</p>'

    open_alerts = sorted(
        (alert for alert in alerts if alert["status"] == "open"),
        key=lambda alert: alert.get("prediction") != "Critical",
    )
    if not open_alerts:
        return '<p class="sv-empty">No open complete-reading alerts.</p>'

    items = []
    for alert in open_alerts[:4]:
        reason = escape(alert.get("alert_reason") or "Complete-reading alert")
        critical = alert.get("prediction") == "Critical"
        tone = "critical" if critical else "warning"
        items.append(f"""
            <li class="sv-alert-row sv-alert-row-{tone}">
              <span class="sv-alert-mark sv-{tone}" aria-hidden="true"><span class="sv-symbol">notifications_active</span></span>
              <div>
                <div class="sv-alert-labels"><strong>{escape(alert["patient_id"])}</strong>
                  {model_badge(alert.get("prediction"))}{arrival_badge(alert.get("arrival_status"))}
                </div>
                <p>{reason} · {measurement_label(alert)}</p>
              </div>
            </li>
        """)
    return f'<ul class="sv-alert-list">{"".join(items)}</ul>'


def overview_header(patients, alerts, incomplete, review, feed):
    counts = (
        len(patients),
        None if alerts is None else sum(item["status"] == "open" for item in alerts),
        None if incomplete is None else sum(item["rule_alert_status"] == "open" for item in incomplete),
        None if review is None else len(review),
        None if feed is None else len(feed),
    )
    cards = "".join(
        stat_card(label, value, detail if value is not None else "Could not load", tone, icon)
        for (label, detail, tone, icon), value in zip((
            ("Assigned patients", "Your patient roster", "blue", "groups"),
            ("Open complete alerts", "Complete readings", "critical", "notifications_active"),
            ("Open incomplete alerts", "Rule-based SpO₂", "warning", "warning"),
            ("Accepted reading flags", "Unusual values and delays", "teal", "monitor_heart"),
            ("Feed review items", "Simulator review queue", "neutral", "fact_check"),
        ), counts)
    )
    page_heading("Overview", "Monitor patients, check alerts and review data quality.")
    st.html(f"""
        <div class="sv-overview">
          <section class="sv-welcome" aria-label="Welcome">
            <div>
              <h2>Smart Vitals</h2>
              <p>An integrated intelligent system for remote patient monitoring</p>
            </div>
            {PULSE}
          </section>
          <section class="sv-stats" aria-label="Monitoring summary">{cards}</section>
        </div>
    """)


def assigned_patients(patients):
    st.html(f"""
        <section class="sv-panel sv-roster">
          <header><h2>Assigned patients</h2><p>Risk groups and recorded conditions</p></header>
          {patient_table(patients)}
        </section>
    """)


def trend_patient(patients):
    panel_heading("Vital trends", "monitoring")
    if not patients:
        st.info("No assigned patients are available for preview.")
        return None
    return st.selectbox(
        "Preview patient", [patient["patient_id"] for patient in patients],
        key="preview_patient", label_visibility="collapsed",
    )


def vital_chart(readings, vital, height):
    label, unit = VITALS[vital]
    axis_label = f"{label} ({unit})"
    points = pd.DataFrame(readings, columns=["timestamp", vital])
    points["timestamp"] = pd.to_datetime(points["timestamp"], format="ISO8601", utc=True, errors="coerce")
    points = points.dropna()
    if points.empty:
        st.info(f"{label} measurements are unavailable for this patient.")
        return
    chart = alt.Chart(points).mark_circle(size=85, opacity=0.87, color="#007A78").encode(
        x=alt.X("timestamp:T", title="Measurement time (UTC)", scale=alt.Scale(type="utc"),
                axis=alt.Axis(format="%d %b %H:%M", labelAngle=0, tickCount=4, labelOverlap="greedy")),
        y=alt.Y(f"{vital}:Q", title=axis_label, scale=alt.Scale(zero=False), axis=alt.Axis(tickCount=5)),
        tooltip=[
            alt.Tooltip("timestamp:T", title="Measurement (UTC)", format="%d %b %Y %H:%M:%S",
                        timeUnit="utcyearmonthdatehoursminutesseconds"),
            alt.Tooltip(f"{vital}:Q", title=axis_label, format=".1f"),
        ],
    ).properties(height=height).configure_view(stroke=None).configure_axis(
        gridColor="#E8EDF3", domainColor="#DDE5ED", labelColor="#475569", titleColor="#334155",
        labelFontSize=12, titleFontSize=12, titlePadding=10,
    )
    st.altair_chart(chart, width="stretch", theme=None)


def latest_preview(reading):
    st.html(f"""
        <div class="sv-latest">
          <div><strong>Latest stored complete reading</strong><p>{measurement_label(reading)}</p></div>
          <div class="sv-latest-facts">
            <span><b>Heart rate</b> {vital_value(reading, "heart_rate")}</span>
            <span><b>SpO₂</b> {vital_value(reading, "spo2")}</span>
            {model_badge(reading.get("prediction"))}{arrival_badge(reading.get("arrival_status"))}
          </div>
        </div>
    """)


def patient_summary(patient, reading, unavailable):
    risk = patient["risk_group"]
    facts = f"""
        <div class="sv-patient-facts">
          <span><b>Age</b> {patient["age"]}</span>
          <span><b>Recorded conditions</b> {escape(condition_text(patient))}</span>
          <span><b>Previous admission</b> {"Yes" if patient["previous_admission"] else "No"}</span>
        </div>
    """
    st.html(f"""
        <div class="sv-patient-summary">
          <h2>{escape(patient["patient_id"])}</h2>
          {badge(f"{risk} profile risk", RISK_CLASSES.get(risk, "neutral"))}
          {facts}
        </div>
    """)
    if reading is not None:
        systolic, diastolic = reading.get("systolic_bp"), reading.get("diastolic_bp")
        blood_pressure = (
            f"{systolic:g}/{diastolic:g} mmHg"
            if systolic is not None and diastolic is not None else "Unavailable"
        )
        vitals = [
            ("Heart rate", vital_value(reading, "heart_rate")),
            ("SpO₂", vital_value(reading, "spo2")),
            ("Blood pressure", blood_pressure),
            ("Temperature", vital_value(reading, "temperature")),
        ]
        if patient.get("diabetic") or reading.get("glucose") is not None:
            vitals.append(("Blood glucose", vital_value(reading, "glucose")))
        cards = "".join(
            f'<div class="sv-vital-card"><span>{label}</span><strong>{escape(value)}</strong></div>'
            for label, value in vitals
        )
        st.html(f"""
            <section class="sv-latest" aria-label="Latest stored complete reading">
              <div class="sv-alert-labels">
                <strong>Latest stored complete reading</strong>
                {model_badge(reading.get("prediction"))}{arrival_badge(reading.get("arrival_status"))}
              </div>
              <p>{measurement_label(reading)}</p>
              <div class="sv-vital-cards">{cards}</div>
            </section>
        """)
    elif unavailable:
        st.warning("Latest complete reading unavailable. See the history error below.")
    else:
        st.info("No stored complete readings for this patient.")


def selected_alert_detail(alert, rule_based=False):
    if rule_based:
        classification = badge("Incomplete · SpO₂ rule", "warning")
        reason = "SpO₂ below the recorded demonstration threshold."
    else:
        classification = model_badge(alert.get("prediction"))
        reason = alert.get("alert_reason") or "Complete-reading alert"
    emphasis = " sv-selected-alert-critical" if not rule_based and alert.get("prediction") == "Critical" else ""
    st.html(f"""
        <div class="sv-selected-alert{emphasis}">
          <div class="sv-alert-labels">
            <strong>{escape(alert["patient_id"])}</strong>
            {classification}{arrival_badge(alert.get("arrival_status"))}
          </div>
          <p>{escape(reason)} · {measurement_label(alert)}</p>
        </div>
    """)


def overview_activity(alerts, incomplete, review, feed):
    counts = (
        ("Stored incomplete events", None if incomplete is None else len(incomplete), "warning"),
        ("Delayed arrival flags", None if review is None else sum(i.get("kind") == "delayed" for i in review), "blue"),
        ("Unusual value flags", None if review is None else sum(i.get("kind") == "unusual_value" for i in review), "teal"),
        ("Feed review items", None if feed is None else len(feed), "neutral"),
    )
    breakdown = "".join(
        f'<li><span><i class="sv-dot sv-{tone}"></i>{label}</span>'
        f'<strong>{value if value is not None else "Unavailable"}</strong></li>'
        for label, value, tone in counts
    )
    st.html(f"""
        <div class="sv-overview-panels">
          <section class="sv-panel">
            <header><h2>Recent open alerts</h2><p>Complete-reading alerts · open Alert centre to acknowledge</p></header>
            {recent_alerts(alerts)}
          </section>
          <section class="sv-panel">
            <header><h2>Data quality review</h2><p>Events and flags can refer to the same reading</p></header>
            <ul class="sv-breakdown">{breakdown}</ul>
          </section>
        </div>
        <footer class="sv-footer">
          <strong>Smart Vitals</strong><span>{PROTOTYPE_LABEL}</span>
          <span class="sv-footer-module">Ravensbourne University London · CMS22301</span>
        </footer>
    """)
