"""Validated OHLC data and deterministic synthetic examples."""
import csv
import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class Bar:
    time: datetime
    open: float
    high: float
    low: float
    close: float

    def __post_init__(self):
        prices = (self.open, self.high, self.low, self.close)
        if self.time.tzinfo is None or self.time.utcoffset() is None:
            raise ValueError("Bar timestamps must include a timezone")
        if not all(math.isfinite(p) and p > 0 for p in prices):
            raise ValueError("Prices must be finite and positive")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("Invalid OHLC range")


def validate_bars(bars):
    if any(a.time >= b.time for a, b in zip(bars, bars[1:])):
        raise ValueError("Bars must have strictly increasing timestamps")
    return bars


def read_csv(path):
    """Read time,open,high,low,close columns; time is ISO 8601 with offset."""
    with open(path, newline="", encoding="utf-8-sig") as stream:
        return parse_csv(stream)


def parse_csv(stream):
    reader = csv.DictReader(stream)
    if not set(("time", "open", "high", "low", "close")).issubset(reader.fieldnames or []):
        raise ValueError("CSV requires time,open,high,low,close columns")
    bars = []
    for row in reader:
        try:
            bars.append(Bar(datetime.fromisoformat(row["time"].replace("Z", "+00:00")),
                            *(float(row[k]) for k in ("open", "high", "low", "close"))))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            raise ValueError(f"Invalid CSV row {reader.line_num}: {exc}") from exc
    return validate_bars(bars)


def synthetic_bars(count=240, seed=42):
    if count < 1:
        raise ValueError("count must be positive")
    rng = random.Random(seed)
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    price = 2000.0
    bars = []
    for i in range(count):
        close = price * (1 + 0.0015 * math.sin(i / 12) + rng.gauss(0, 0.0015))
        high = max(price, close) * (1 + rng.random() * 0.001)
        low = min(price, close) * (1 - rng.random() * 0.001)
        bars.append(Bar(start + timedelta(hours=i), price, high, low, close))
        price = close
    return bars
