"""SpO2 threshold checks for the synthetic-data prototype.

This module does not provide clinical guidance. It is not yet connected
to the API, database, feed or dashboard.
"""

import math
from numbers import Real


def is_valid_spo2(value):
    """Return whether a value is a finite number between 0 and 100."""
    return (
        isinstance(value, Real)
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 100
    )


def check_spo2_threshold(spo2, threshold):
    """Check a synthetic SpO2 value against a configured threshold.

    Returns one of:
    - missing_spo2
    - invalid_spo2
    - no_threshold
    - below_threshold
    - at_or_above_threshold

    The threshold is a project demonstration setting, not clinical advice.
    """
    if spo2 is None:
        return "missing_spo2"

    if not is_valid_spo2(spo2):
        return "invalid_spo2"

    if threshold is None:
        return "no_threshold"

    if not is_valid_spo2(threshold):
        raise ValueError("Threshold must be a finite number between 0 and 100")

    if spo2 < threshold:
        return "below_threshold"

    return "at_or_above_threshold"