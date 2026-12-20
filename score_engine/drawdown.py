"""Shared price arithmetic for daily, historical and validation code."""
from decimal import Decimal


def drawdown_pct(close, high):
    """Use price decimals before division so inclusive tiers stay inclusive."""
    price, peak = Decimal(str(close)), Decimal(str(high))
    return float((peak - price) * 100 / peak)
