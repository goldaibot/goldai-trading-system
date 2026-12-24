"""Long-only bar simulation. Signals at close execute at the next open."""
import math
from dataclasses import dataclass

from .data import validate_bars
from .risk import RiskConfig, position_size


@dataclass(frozen=True)
class Trade:
    entry_time: object
    exit_time: object
    quantity: float
    entry: float
    exit: float
    pnl: float
    reason: str


@dataclass
class Result:
    initial_equity: float
    equity: list
    trades: list
    halted: bool = False

    @property
    def final_equity(self):
        return self.equity[-1] if self.equity else self.initial_equity

    @property
    def max_drawdown(self):
        peak = self.initial_equity
        worst = 0.0
        for value in self.equity:
            peak = max(peak, value)
            worst = max(worst, (peak - value) / peak)
        return worst


def run_backtest(bars, signals, initial_equity=10000.0, risk=None, fee_rate=0.0002,
                 drawdown_limit=None, prior_peak=None):
    validate_bars(bars)
    if len(bars) != len(signals):
        raise ValueError("Signals must align with bars")
    if not math.isfinite(initial_equity) or initial_equity <= 0:
        raise ValueError("Initial equity must be positive and finite")
    if not math.isfinite(fee_rate) or not 0 <= fee_rate < 1:
        raise ValueError("fee_rate must be in [0, 1)")
    if drawdown_limit is not None and not 0 < drawdown_limit < 1:
        raise ValueError("drawdown_limit must be in (0, 1)")
    if prior_peak is not None and (not math.isfinite(prior_peak) or prior_peak <= 0):
        raise ValueError("prior_peak must be positive and finite")
    risk = risk or RiskConfig()
    cash = initial_equity
    qty = 0.0
    entry = entry_time = None
    trades, equity = [], []
    peak = max(initial_equity, prior_peak or initial_equity)
    halted = False

    def close_position(price, time, reason):
        nonlocal cash, qty, entry, entry_time
        proceeds = qty * price * (1 - fee_rate)
        cost = qty * entry * (1 + fee_rate)
        cash += proceeds
        trades.append(Trade(entry_time, time, qty, entry, price, proceeds - cost, reason))
        qty = 0.0
        entry = entry_time = None

    for i, bar in enumerate(bars):
        signal = signals[i - 1] if i else None
        exited_at_open = False
        if qty:
            stop = entry * (1 - risk.stop_fraction)
            if bar.open <= stop:
                close_position(bar.open, bar.time, "gap_stop")
                exited_at_open = True
            elif signal is False:
                close_position(bar.open, bar.time, "signal")
        if not qty and not halted and not exited_at_open and signal is True:
            qty = position_size(cash, bar.open, risk, fee_rate)
            if qty:
                entry, entry_time = bar.open, bar.time
                cash -= qty * entry * (1 + fee_rate)
        if qty:
            stop = entry * (1 - risk.stop_fraction)
            if bar.low <= stop:
                close_position(stop, bar.time, "stop")
        marked = cash + qty * bar.close
        peak = max(peak, marked)
        if drawdown_limit is not None and marked <= peak * (1 - drawdown_limit):
            if qty:
                close_position(bar.close, bar.time, "drawdown")
            halted = True
        if i == len(bars) - 1 and qty:
            close_position(bar.close, bar.time, "end")
        equity.append(cash + (qty * bar.close if qty else 0))
    return Result(initial_equity, equity, trades, halted)
