import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from goldai.backtest import run_backtest
from goldai.data import Bar, read_csv, synthetic_bars, validate_bars
from goldai.indicators import sma
from goldai.risk import RiskConfig, position_size
from goldai.signals import moving_average_signals


def bar(i, opening=100, high=101, low=99, close=100):
    return Bar(datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(hours=i),
               opening, high, low, close)


class ResearchTests(unittest.TestCase):
    def test_sma_and_warmup(self):
        self.assertEqual(sma([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5])
        with self.assertRaises(ValueError):
            sma([1], 0)
        with self.assertRaises(ValueError):
            sma([float("nan")], 1)

    def test_data_validation(self):
        with self.assertRaises(ValueError):
            bar(0, high=98)
        with self.assertRaises(ValueError):
            validate_bars([bar(1), bar(0)])
        self.assertEqual(synthetic_bars(10, 7), synthetic_bars(10, 7))

    def test_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bars.csv"
            path.write_text("time,open,high,low,close\n2024-01-01T00:00:00Z,100,101,99,100\n",
                            encoding="utf-8")
            self.assertEqual(read_csv(path), [bar(0)])
            path.write_text("time,open,high,low,close\n2024-01-01,100,101,99,100\n",
                            encoding="utf-8")
            with self.assertRaises(ValueError):
                read_csv(path)

    def test_signals(self):
        signals = moving_average_signals(synthetic_bars(8), 2, 4)
        self.assertEqual(signals[:3], [None] * 3)
        with self.assertRaises(ValueError):
            moving_average_signals([], 4, 2)

    def test_size_respects_exposure_and_risk(self):
        risk = RiskConfig(0.01, 0.02, 0.5)
        qty = position_size(10000, 100, risk, 0.001)
        self.assertLessEqual(qty * 100 * 1.001, 5000.000001)
        self.assertLessEqual(qty * 100 * (0.02 + 0.001 * 1.98), 100.000001)
        with self.assertRaises(ValueError):
            RiskConfig(stop_fraction=0)

    def test_next_open_and_fees(self):
        bars = [bar(0), bar(1, 110, 112, 109, 111), bar(2, 115, 116, 114, 115)]
        result = run_backtest(bars, [True, False, True], 10000, fee_rate=0.001)
        trade = result.trades[0]
        self.assertEqual((trade.entry, trade.exit, trade.reason), (110, 115, "signal"))
        self.assertAlmostEqual(result.final_equity, 10000 + trade.pnl)
        self.assertEqual(trade.entry_time, bars[1].time)

    def test_stop_and_gap(self):
        stopped = run_backtest([bar(0), bar(1, 100, 101, 97, 99)], [True, True], fee_rate=0)
        self.assertEqual(stopped.trades[0].reason, "stop")
        self.assertEqual(stopped.trades[0].exit, 98)
        gapped = run_backtest([bar(0), bar(1), bar(2, 90, 91, 89, 90)],
                              [True, True, False], fee_rate=0)
        self.assertEqual(gapped.trades[0].reason, "gap_stop")
        self.assertEqual(gapped.trades[0].exit, 90)
        self.assertGreater(gapped.max_drawdown, 0)

    def test_empty_and_invalid(self):
        self.assertEqual(run_backtest([], []).final_equity, 10000)
        with self.assertRaises(ValueError):
            run_backtest([bar(0)], [])
        with self.assertRaises(ValueError):
            run_backtest([], [], fee_rate=-1)


if __name__ == "__main__":
    unittest.main()
