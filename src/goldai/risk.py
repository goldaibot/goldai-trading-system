"""Risk controls for unleveraged, fractional research positions."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RiskConfig:
    risk_fraction: float = 0.01
    stop_fraction: float = 0.02
    max_exposure: float = 1.0

    def __post_init__(self):
        for name in ("risk_fraction", "stop_fraction", "max_exposure"):
            value = getattr(self, name)
            if not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError(f"{name} must be in (0, 1]")
        if self.stop_fraction == 1:
            raise ValueError("stop_fraction must be below 1")


def position_size(equity, price, config, fee_rate=0.0):
    if not all(math.isfinite(v) for v in (equity, price, fee_rate)):
        raise ValueError("Sizing inputs must be finite")
    if equity < 0 or price <= 0 or not 0 <= fee_rate < 1:
        raise ValueError("Invalid sizing inputs")
    # Include entry and estimated stop-exit fees in the risk budget.
    loss_per_unit = price * (config.stop_fraction + fee_rate * (2 - config.stop_fraction))
    return min(equity * config.risk_fraction / loss_per_unit,
               equity * config.max_exposure / (price * (1 + fee_rate)))
