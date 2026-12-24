"""Long-only example signals computed at each bar close."""
from .indicators import sma


def moving_average_signals(bars, fast=10, slow=30):
    if not 0 < fast < slow:
        raise ValueError("Require 0 < fast < slow")
    closes = [bar.close for bar in bars]
    a, b = sma(closes, fast), sma(closes, slow)
    return [None if x is None or y is None else x > y for x, y in zip(a, b)]
