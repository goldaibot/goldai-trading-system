"""Command-line research interface."""
import argparse
import json

from .backtest import run_backtest
from .data import read_csv, synthetic_bars
from .risk import RiskConfig
from .signals import moving_average_signals


def main(argv=None):
    parser = argparse.ArgumentParser(description="Research-only GoldAI backtester")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "backtest"):
        cmd = commands.add_parser(name)
        if name == "backtest":
            cmd.add_argument("csv", help="OHLC CSV with timezone-aware ISO timestamps")
        else:
            cmd.add_argument("--seed", type=int, default=42)
            cmd.add_argument("--bars", type=int, default=240)
        cmd.add_argument("--fast", type=int, default=10)
        cmd.add_argument("--slow", type=int, default=30)
        cmd.add_argument("--equity", type=float, default=10000)
        cmd.add_argument("--fee", type=float, default=0.0002)
        cmd.add_argument("--risk", type=float, default=0.01)
        cmd.add_argument("--stop", type=float, default=0.02)
        cmd.add_argument("--exposure", type=float, default=1.0)
    args = parser.parse_args(argv)
    try:
        bars = (synthetic_bars(args.bars, args.seed) if args.command == "demo"
                else read_csv(args.csv))
        if not bars:
            raise ValueError("No bars supplied")
        signals = moving_average_signals(bars, args.fast, args.slow)
        risk = RiskConfig(args.risk, args.stop, args.exposure)
        result = run_backtest(bars, signals, args.equity, risk, args.fee)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "bars": len(bars), "initial_equity": result.initial_equity,
        "final_equity": round(result.final_equity, 2),
        "return_pct": round((result.final_equity / result.initial_equity - 1) * 100, 3),
        "max_drawdown_pct": round(result.max_drawdown * 100, 3),
        "trades": len(result.trades),
        "winning_trades": sum(t.pnl > 0 for t in result.trades),
    }, indent=2))


if __name__ == "__main__":
    main()
