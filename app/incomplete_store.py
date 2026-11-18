"""Storage for selected incomplete synthetic readings.

The caller must validate the event and normalise its timestamp before
calling this function.
"""

import json

from app.database import get_connection
from app.spo2_check import check_spo2_threshold


OPTIONAL_VITALS = (
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "temperature",
    "glucose",
)


def equivalent_payloads(stored_json, submitted):
    """Compare validated readings, treating missing vital fields as null."""
    stored = json.loads(stored_json)
    current = dict(submitted)

    for field in OPTIONAL_VITALS:
        stored.setdefault(field, None)
        current.setdefault(field, None)

    return stored == current


class EventConflictError(Exception):
    """An event ID is already associated with different data."""


def save_incomplete_reading(payload, missing_fields, received_at):
    """Save an incomplete event and any rule-based alert atomically.

    The caller must provide an identified event for a known patient.
    The payload must contain an event ID, patient ID and timestamp.

    Returns the stored assessment and whether a rule alert exists.
    An identical retry returns the original result.
    """
    event_id = payload["event_id"]
    patient_id = payload["patient_id"]
    timestamp = payload["timestamp"]

    # Preserve the validated payload as received.
    payload_json = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    missing_fields_json = json.dumps(
        sorted(missing_fields),
        separators=(",", ":"),
    )

    connection = get_connection()

    try:
        with connection:
            # Obtain the write lock before checking event IDs.
            connection.execute("BEGIN IMMEDIATE")

            complete = connection.execute(
                "SELECT event_id FROM readings WHERE event_id = ?",
                (event_id,),
            ).fetchone()

            if complete is not None:
                raise EventConflictError(
                    "Event ID already belongs to a complete reading"
                )

            existing = connection.execute(
                """
                SELECT payload_json, missing_fields_json, spo2_assessment
                FROM incomplete_readings
                WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()

            if existing is not None:
                if (
                    not equivalent_payloads(
                        existing["payload_json"],
                        payload,
                    )
                    or existing["missing_fields_json"] != missing_fields_json
                ):
                    raise EventConflictError(
                        "Event ID already belongs to a different incomplete event"
                    )

                alert = connection.execute(
                    """
                    SELECT event_id
                    FROM incomplete_rule_alerts
                    WHERE event_id = ?
                    """,
                    (event_id,),
                ).fetchone()

                return {
                    "already_stored": True,
                    "spo2_assessment": existing["spo2_assessment"],
                    "rule_alert_created": alert is not None,
                }

            patient = connection.execute(
                "SELECT clinician_id FROM patients WHERE patient_id = ?",
                (patient_id,),
            ).fetchone()

            if patient is None:
                raise ValueError("Patient not found")

            threshold_row = connection.execute(
                "SELECT spo2_min FROM patient_thresholds WHERE patient_id = ?",
                (patient_id,),
            ).fetchone()

            threshold = (
                threshold_row["spo2_min"]
                if threshold_row is not None
                else None
            )

            spo2 = payload.get("spo2")
            assessment = check_spo2_threshold(spo2, threshold)

            connection.execute(
                """
                INSERT INTO incomplete_readings (
                    event_id,
                    patient_id,
                    timestamp,
                    received_at,
                    payload_json,
                    missing_fields_json,
                    spo2_assessment
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    patient_id,
                    timestamp,
                    received_at,
                    payload_json,
                    missing_fields_json,
                    assessment,
                ),
            )

            alert_created = assessment == "below_threshold"

            if alert_created:
                connection.execute(
                    """
                    INSERT INTO incomplete_rule_alerts (
                        event_id,
                        clinician_id,
                        created_at,
                        spo2_value,
                        spo2_min_at_alert,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        patient["clinician_id"],
                        received_at,
                        spo2,
                        threshold,
                        "open",
                    ),
                )

            return {
                "already_stored": False,
                "spo2_assessment": assessment,
                "rule_alert_created": alert_created,
            }
    finally:
        connection.close()