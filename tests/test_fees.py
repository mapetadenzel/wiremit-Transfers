from decimal import Decimal

import pytest

from app.fees import calculate_fee


@pytest.mark.parametrize(
    "amount, expected",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
    ],
)
def test_brief_examples(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)


def test_minimum_fee_applies_just_below_the_threshold():
    # 3% of 66.00 is 1.98, so the minimum of 2.00 applies
    assert calculate_fee("66.00") == Decimal("2.00")


def test_fee_keeps_cents():
    # 3% of 75 is 2.25, which must not be rounded to whole dollars
    assert calculate_fee("75.00") == Decimal("2.25")


def test_half_cent_rounds_up():
    # 3% of 83.50 is exactly 2.505, which rounds up to 2.51
    assert calculate_fee("83.50") == Decimal("2.51")


def test_accepts_float_input():
    assert calculate_fee(66.67) == Decimal("2.00")


def test_returns_decimal_not_float():
    assert isinstance(calculate_fee(100), Decimal)