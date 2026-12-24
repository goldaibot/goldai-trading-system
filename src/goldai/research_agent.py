"""Bounded walk-forward strategy research. This module never connects to a broker."""
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .ai_engine import features, fit_model, probability
from .backtest import run_backtest
from .data import validate_bars
from .risk import RiskConfig
from .signals import moving_average_signals


@dataclass(frozen=True, order=True)
class Candidate:
    fast: int
    slow: int

    def __post_init__(self):
        if not 0 < self.fast < self.slow:
            raise ValueError("Require 0 < fast < slow")


DEFAULT_CANDIDATES = tuple(Candidate(fast, slow)
                           for fast in (5, 10, 15)
                           for slow in (20, 30, 45))


@dataclass(frozen=True)
class AgentConfig:
    initial_equity: float = 10000.0
    risk_fraction: float = 0.005
    stop_fraction: float = 0.02
    max_exposure: float = 0.25
    fee_rate: float = 0.0002
    max_validation_drawdown: float = 0.03
    max_portfolio_drawdown: float = 0.05
    min_validation_trades: int = 2

    def __post_init__(self):
        import math
        if not math.isfinite(self.initial_equity) or self.initial_equity <= 0:
            raise ValueError("initial_equity must be positive and finite")
        self.risk_config()
        if not math.isfinite(self.fee_rate) or not 0 <= self.fee_rate < 1:
            raise ValueError("fee_rate must be in [0, 1)")
        if not math.isfinite(self.max_validation_drawdown) or not 0 < self.max_validation_drawdown < 1:
            raise ValueError("max_validation_drawdown must be in (0, 1)")
        if not math.isfinite(self.max_portfolio_drawdown) or not 0 < self.max_portfolio_drawdown < 1:
            raise ValueError("max_portfolio_drawdown must be in (0, 1)")
        if self.min_validation_trades < 1:
            raise ValueError("min_validation_trades must be positive")

    def risk_config(self):
        return RiskConfig(self.risk_fraction, self.stop_fraction, self.max_exposure)


def evaluate_window(bars, start, end, candidate, config, equity):
    """Use preceding bars for indicator warm-up, never for trades in the window."""
    if not 0 < start < end <= len(bars):
        raise ValueError("Invalid evaluation window")
    history = bars[:end]
    signals = moving_average_signals(history, candidate.fast, candidate.slow)
    return evaluate_signals_window(bars, signals, start, end, config, equity)


def evaluate_signals_window(bars, signals, start, end, config, equity, prior_peak=None):
    if not 0 < start < end <= len(bars):
        raise ValueError("Invalid evaluation window")
    # The first window bar may trade on the previous close's signal.
    window = bars[start - 1:end]
    window_signals = signals[start - 1:end]
    return run_backtest(window, window_signals, equity, config.risk_config(), config.fee_rate,
                        config.max_portfolio_drawdown, prior_peak)


def model_signals(bars, train_start, validation_start, end):
    """Fit strictly before validation; predict with frozen weights through the test."""
    rows = features(bars[:end])
    samples = [(row, float(bars[i + 1].close > bars[i].close))
               for i, row in rows if train_start <= i and i + 1 < validation_start]
    if not samples:
        raise ValueError("Not enough data to fit the model")
    weights = fit_model(samples)
    return {i: probability(weights, row) for i, row in rows}, weights


def summarize(result):
    return {
        "return_fraction": result.final_equity / result.initial_equity - 1,
        "max_drawdown": result.max_drawdown,
        "trades": len(result.trades),
        "final_equity": result.final_equity,
    }


def run_research(bars, *, train_bars=120, test_bars=40, cycles=3,
                 candidates=DEFAULT_CANDIDATES, config=None):
    """Select on past validation data, then simulate on the next unseen window."""
    validate_bars(bars)
    config = config or AgentConfig()
    candidates = tuple(sorted(set(candidates)))
    if not candidates or len(candidates) > 100:
        raise ValueError("Provide 1 to 100 distinct candidates")
    if not 1 <= cycles <= 100 or test_bars < 2:
        raise ValueError("cycles must be 1..100 and test_bars at least 2")
    warmup = max(c.slow for c in candidates)
    split = int(train_bars * 0.65)
    if split < warmup or train_bars - split < 2:
        raise ValueError("Training window too short for candidate warm-up and validation")
    if len(bars) < train_bars + test_bars:
        raise ValueError("Not enough bars for one complete unseen test window")
    equity = config.initial_equity
    peak = equity
    drawdown = 0.0
    halted = False
    rounds = []
    for i in range(cycles):
        test_start = train_bars + i * test_bars
        test_end = test_start + test_bars
        if test_end > len(bars):
            break
        # Rolling training window. The final 35% is reserved for selection.
        validation_start = test_start - train_bars + split
        trials = []
        eligible = []
        def trial(description, signals):
            result = evaluate_signals_window(bars, signals, validation_start, test_start,
                                             config, config.initial_equity)
            metrics = summarize(result)
            score = metrics["return_fraction"] - metrics["max_drawdown"]
            passed = (metrics["trades"] >= config.min_validation_trades
                      and metrics["max_drawdown"] <= config.max_validation_drawdown
                      and score > 0)
            trials.append({"candidate": description, **metrics, "score": score, "eligible": passed})
            if passed:
                eligible.append((score, description, signals))

        for candidate in candidates:
            signals = moving_average_signals(bars[:test_end], candidate.fast, candidate.slow)
            trial({"type": "sma", **asdict(candidate)}, signals)
        probabilities, weights = model_signals(
            bars, test_start - train_bars, validation_start, test_end)
        for threshold in (0.5, 0.55, 0.6):
            signals = [probabilities[j] >= threshold if j in probabilities else None
                       for j in range(test_end)]
            trial({"type": "logistic", "threshold": threshold, "weights": weights}, signals)
        # Stable tie break favors the first candidate in the predeclared order.
        selected = max(eligible, key=lambda item: item[0]) if eligible else None
        chosen = selected[1] if selected else None
        if chosen:
            result = evaluate_signals_window(bars, selected[2], test_start, test_end, config,
                                             equity, peak)
            test_metrics = summarize(result)
            test_metrics["trades_detail"] = [
                {**asdict(t), "entry_time": t.entry_time.isoformat(),
                 "exit_time": t.exit_time.isoformat()} for t in result.trades]
            halted = result.halted
            for value in result.equity:
                peak = max(peak, value)
                drawdown = max(drawdown, (peak - value) / peak)
            equity = result.final_equity
        else:
            test_metrics = {"return_fraction": 0.0, "max_drawdown": 0.0,
                            "trades": 0, "final_equity": equity}
        rounds.append({
            "cycle": i + 1,
            "validation_start": bars[validation_start].time.isoformat(),
            "test_start": bars[test_start].time.isoformat(),
            "test_end": bars[test_end - 1].time.isoformat(),
            "selected": chosen,
            "last_close_signal": ("LONG" if selected[2][test_end - 1] is True else "FLAT")
            if selected and not halted else "FLAT",
            "validation_trials": trials,
            "unseen_test": test_metrics,
        })
        if halted:
            break
    return {
        "mode": "historical_paper_research",
        "config": asdict(config),
        "train_bars": train_bars, "test_bars": test_bars,
        "cycles_completed": len(rounds),
        "initial_equity": config.initial_equity, "final_equity": equity,
        "return_fraction": equity / config.initial_equity - 1,
        "max_drawdown": drawdown, "cycles": rounds, "halted_by_drawdown": halted,
    }


def save_report(report, path):
    """Atomically replace the requested report after writing complete JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()
