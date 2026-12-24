"""Command-line research interface."""
import argparse
import json

from .backtest import run_backtest
from .ai_engine import evaluate_model
from .data import read_csv, synthetic_bars
from .risk import RiskConfig
from .signals import moving_average_signals
from .research_agent import AgentConfig, run_research, save_report
from .watch import watch_research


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
        cmd.add_argument("--evaluate-model", action="store_true",
                         help="Also report chronological logistic-model holdout metrics")
    agent = commands.add_parser("agent", help="Run bounded historical strategy research")
    agent.add_argument("--csv", help="OHLC CSV; defaults to synthetic data")
    agent.add_argument("--seed", type=int, default=42)
    agent.add_argument("--cycles", type=int, default=3)
    agent.add_argument("--train-bars", type=int, default=120)
    agent.add_argument("--test-bars", type=int, default=40)
    agent.add_argument("--equity", type=float, default=10000)
    agent.add_argument("--report", default="runs/research-report.json")
    agent.add_argument("--watch", action="store_true", help="Poll a CSV for changed snapshots")
    agent.add_argument("--poll-seconds", type=float, default=30)
    agent.add_argument("--max-runs", type=int, default=0, help="Watch limit; 0 runs until Ctrl+C")
    args = parser.parse_args(argv)
    try:
        if args.command == "agent":
            if not 1 <= args.cycles <= 100 or args.train_bars < 1 or args.test_bars < 2:
                raise ValueError("Invalid cycle or window settings")
            if args.watch:
                if not args.csv:
                    raise ValueError("--watch requires --csv")
                watch_research(args.csv, args.report, cycles=args.cycles,
                               train_bars=args.train_bars, test_bars=args.test_bars,
                               config=AgentConfig(initial_equity=args.equity),
                               poll_seconds=args.poll_seconds, max_runs=args.max_runs)
                return
            total = args.train_bars + args.cycles * args.test_bars
            if total > 100000:
                raise ValueError("Requested synthetic dataset exceeds 100000 bars")
            bars = read_csv(args.csv) if args.csv else synthetic_bars(total, args.seed)
            report = run_research(bars, train_bars=args.train_bars, test_bars=args.test_bars,
                                  cycles=args.cycles, config=AgentConfig(initial_equity=args.equity))
            report["data_source"] = "csv" if args.csv else "synthetic"
            save_report(report, args.report)
            print(json.dumps({k: report[k] for k in
                              ("mode", "data_source", "cycles_completed", "initial_equity",
                               "final_equity", "return_fraction", "max_drawdown")},
                             indent=2))
            print(f"Report: {args.report}")
            return
        bars = (synthetic_bars(args.bars, args.seed) if args.command == "demo"
                else read_csv(args.csv))
        if not bars:
            raise ValueError("No bars supplied")
        signals = moving_average_signals(bars, args.fast, args.slow)
        risk = RiskConfig(args.risk, args.stop, args.exposure)
        result = run_backtest(bars, signals, args.equity, risk, args.fee)
        model = evaluate_model(bars) if args.evaluate_model else None
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    summary = {
        "bars": len(bars), "initial_equity": result.initial_equity,
        "final_equity": round(result.final_equity, 2),
        "return_pct": round((result.final_equity / result.initial_equity - 1) * 100, 3),
        "max_drawdown_pct": round(result.max_drawdown * 100, 3),
        "trades": len(result.trades),
        "winning_trades": sum(t.pnl > 0 for t in result.trades),
    }
    if model is not None:
        summary["model"] = model
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
