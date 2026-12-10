from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")   # 3%
MIN_FEE = Decimal("2.00")    # minimum fee in USD
CENT = Decimal("0.01")


def calculate_fee(amount) -> Decimal:
    """Return the fee in USD: 3% of the amount, minimum 2.00, rounded to cents."""
    # str() first, so a float like 66.67 becomes exactly "66.67"
    amount = Decimal(str(amount))
    fee = (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)