"""Indicators aligned to the input bars. Warm-up values are None."""
import math


def sma(values, period):
    if not isinstance(period, int) or period < 1:
        raise ValueError("period must be a positive integer")
    if not all(math.isfinite(v) for v in values):
        raise ValueError("values must be finite")
    out = []
    total = 0.0
    for i, value in enumerate(values):
        total += value
        if i >= period:
            total -= values[i - period]
        out.append(total / period if i >= period - 1 else None)
    return out
