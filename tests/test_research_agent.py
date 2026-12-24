import json
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

from goldai.backtest import run_backtest
from goldai.data import Bar, synthetic_bars
from goldai.research_agent import AgentConfig, Candidate, run_research, save_report
from goldai.risk import RiskConfig
from goldai.watch import watch_research


class AgentTests(unittest.TestCase):
    def test_repeatable_and_bounded(self):
        bars = synthetic_bars(240)
        report = run_research(bars, cycles=3)
        self.assertEqual(report, run_research(bars, cycles=3))
        self.assertEqual(report["cycles_completed"], 3)
        self.assertEqual(len(report["cycles"][0]["validation_trials"]), 12)
        self.assertTrue(all("unseen_test" in c for c in report["cycles"]))

    def test_future_cannot_change_selection(self):
        bars = synthetic_bars(200)
        changed = list(bars)
        for i in range(120, len(changed)):
            b = changed[i]
            changed[i] = replace(b, open=b.open * 2, high=b.high * 2,
                                 low=b.low * 2, close=b.close * 2)
        a = run_research(bars, cycles=1)["cycles"][0]
        b = run_research(changed, cycles=1)["cycles"][0]
        self.assertEqual(a["selected"], b["selected"])
        self.assertEqual(a["validation_trials"], b["validation_trials"])

    def test_cash_when_no_candidate_qualifies(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start + timedelta(hours=i), 100, 100, 100, 100) for i in range(160)]
        report = run_research(bars, cycles=1)
        self.assertIsNone(report["cycles"][0]["selected"])
        self.assertEqual(report["final_equity"], 10000)
        self.assertEqual(report["cycles"][0]["last_close_signal"], "FLAT")

    def test_drawdown_halts_and_prevents_reentry(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        bars = [Bar(start, 100, 101, 99, 100),
                Bar(start + timedelta(hours=1), 100, 100, 94, 94),
                Bar(start + timedelta(hours=2), 94, 96, 93, 95)]
        result = run_backtest(bars, [True] * 3, 10000, RiskConfig(1, 0.1, 1),
                              fee_rate=0, drawdown_limit=0.05)
        self.assertTrue(result.halted)
        self.assertEqual(len(result.trades), 1)
        self.assertEqual(result.trades[0].reason, "drawdown")

    def test_invalid_settings(self):
        with self.assertRaises(ValueError):
            AgentConfig(max_portfolio_drawdown=0)
        with self.assertRaises(ValueError):
            Candidate(20, 10)
        with self.assertRaises(ValueError):
            run_research(synthetic_bars(50))
        with self.assertRaises(ValueError):
            run_research(synthetic_bars(200), cycles=101)

    def test_report_is_valid_json(self):
        report = run_research(synthetic_bars(160), cycles=1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "report.json"
            save_report(report, path)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), report)
            self.assertFalse(path.with_name(path.name + ".tmp").exists())

    def test_watch_processes_one_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "prices.csv"
            destination = Path(directory) / "report.json"
            rows = ["time,open,high,low,close"]
            for b in synthetic_bars(160):
                rows.append(f"{b.time.isoformat()},{b.open},{b.high},{b.low},{b.close}")
            source.write_text("\n".join(rows), encoding="utf-8")
            self.assertEqual(watch_research(source, destination, cycles=1, max_runs=1), 1)
            reports = list(Path(directory).glob("report-*.json"))
            self.assertEqual(len(reports), 1)
            self.assertIn("input_sha256", json.loads(reports[0].read_text(encoding="utf-8")))
