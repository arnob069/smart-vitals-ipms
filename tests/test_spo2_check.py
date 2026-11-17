"""Tests for the standalone synthetic SpO2 threshold check."""

import pytest

from app.spo2_check import check_spo2_threshold


def test_missing_spo2_is_reported():
    assert check_spo2_threshold(None, 90) == "missing_spo2"


@pytest.mark.parametrize("value", [-1, 101, "85", True, float("nan")])
def test_invalid_spo2_is_reported(value):
    assert check_spo2_threshold(value, 90) == "invalid_spo2"


def test_missing_threshold_is_reported():
    assert check_spo2_threshold(85, None) == "no_threshold"


def test_value_below_threshold_is_reported():
    assert check_spo2_threshold(89, 90) == "below_threshold"


@pytest.mark.parametrize("value", [90, 91])
def test_value_at_or_above_threshold_is_reported(value):
    assert check_spo2_threshold(value, 90) == "at_or_above_threshold"


@pytest.mark.parametrize("threshold", [-1, 101, True, float("inf")])
def test_invalid_configured_threshold_raises_error(threshold):
    with pytest.raises(ValueError):
        check_spo2_threshold(85, threshold)