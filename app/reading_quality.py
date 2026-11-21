"""Review and timing policy for the synthetic demonstration."""

from datetime import datetime, timedelta

from simulator.live_feed import INTERVAL_SECONDS


# Allow three feed intervals to absorb short waits and retries.
FRESHNESS_WINDOW = timedelta(seconds=3 * INTERVAL_SECONDS)

# Broad single-field screening ranges from the earlier batch fault exercise.
# Crossing a range creates a review flag only.
DEMO_REVIEW_RANGES = {
    "heart_rate": (20, 250, "beats/min"),
    "spo2": (50, 100, "%"),
    "systolic_bp": (40, 300, "mmHg"),
    "diastolic_bp": (20, 200, "mmHg"),
    "temperature": (25, 45, "degrees Celsius"),
}


def receipt_timing(timestamp, received_at):
    """Describe freshness at first receipt, including older records."""
    try:
        measured = datetime.fromisoformat(timestamp)
        received = datetime.fromisoformat(received_at)
        if measured.utcoffset() is None or received.utcoffset() is None:
            return {"arrival_status": "unknown", "receipt_delay_seconds": None}
    except (TypeError, ValueError):
        return {"arrival_status": "unknown", "receipt_delay_seconds": None}

    delay = received - measured
    return {
        "arrival_status": "delayed" if delay > FRESHNESS_WINDOW else "within_window",
        "receipt_delay_seconds": delay.total_seconds(),
    }


def reading_review_flags(values, arrival_status):
    """Identify selected unusual measurements and delayed arrivals."""
    flags = []
    for field, (lower, upper, unit) in DEMO_REVIEW_RANGES.items():
        value = values.get(field)
        if value is not None and not lower <= value <= upper:
            flags.append({
                "kind": "unusual_value",
                "field": field,
                "value": value,
                "reason": f"Outside the demo review range of {lower} to {upper} {unit}",
            })

    if arrival_status == "delayed":
        flags.append({
            "kind": "delayed",
            "field": "timestamp",
            "value": None,
            "reason": f"Arrived more than {FRESHNESS_WINDOW.total_seconds():g} seconds after measurement",
        })
    return flags
