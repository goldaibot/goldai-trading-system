# GoldAI Trading System

A research-only Python framework for evaluating simple long-only gold trading signals. It includes deterministic synthetic data, CSV ingestion, moving averages, risk sizing and a bar-by-bar simulator. It does not connect to a broker or place orders.

## Quick start

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m goldai.cli demo
python -m pytest
```

On macOS or Linux, activate with `source .venv/bin/activate`. The core uses the Python standard library. Without installing development tools, run `python -m unittest discover -s tests` after installing the package with `python -m pip install -e .`.

## Research agent

Run `python -m goldai.cli agent` to start a bounded, historical strategy-selection
loop on synthetic data. It trains a logistic model, compares candidates on
validation data, and tests the selected strategy on unseen windows. Reports
are saved under `runs/`. See [agent instructions](docs/research-agent.md).
The agent has no broker connection or live-order capability.

## Research with your data

```bash
python -m goldai.cli backtest prices.csv --fast 10 --slow 30 --equity 10000 --risk 0.01 --stop 0.02 --fee 0.0002
python -m goldai.cli demo --help
```

CSV requires `time,open,high,low,close` columns. Timestamps must be ISO 8601 with a timezone and strictly increasing. Prices must be positive and finite, with valid OHLC ranges. For example

```csv
time,open,high,low,close
2024-01-01T00:00:00Z,2000,2005,1998,2003
2024-01-01T01:00:00Z,2003,2008,2001,2006
```

Use enough bars for the slow moving average. The CLI prints a JSON summary. Fees and risk parameters are fractions, so 0.01 means 1%.

## Simulation assumptions

- The strategy holds a long position when the fast simple moving average exceeds the slow average. Signals use closing prices and execute at the next bar's open.
- Position size is capped by the risk budget and available cash, with an optional exposure cap. Fractional units are allowed. A fixed stop is measured from the entry price.
- Stops fill at the stop price when the bar crosses it, or at the open if the market gaps below it. Entry and exit each incur the configured proportional fee. Open positions are closed at the final close.
- Drawdown uses end-of-bar marked equity. The model omits spread, slippage, financing, contract sizes, taxes, margin, liquidity and intrabar price paths. Real losses can exceed the risk budget.

## Structure

- `src/goldai/data.py` validates bars and reads CSV.
- `src/goldai/indicators.py` and `signals.py` calculate indicators and signals.
- `src/goldai/risk.py` sizes positions.
- `src/goldai/backtest.py` simulates trades and tracks equity.
- `src/goldai/cli.py` exposes the command line.
- `tests/` contains automated regression tests.

## Safety

The example is educational and provides no investment recommendation or guarantee of returns. Validate data and test on held-out periods. Never commit credentials or private trading data. MetaTrader 5 integration and live execution are future milestones and are not implemented. Any execution adapter should default to disabled and be tested on a demo account with hard risk limits.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [LICENSE](LICENSE).


## AI research and MetaTrader data export

Run `python -m goldai.cli demo --evaluate-model` or add `--evaluate-model`
to a CSV backtest to report a chronological holdout evaluation of a small logistic
model. The model predicts next-close direction using trailing returns and volatility.
Its accuracy is compared with the proportion of upward moves. Model predictions
are currently separate from the moving-average trading strategy.

For MetaTrader 5, copy `mql5/GoldAI_Export.mq5` into the terminal's
`MQL5/Scripts` folder and compile it in MetaEditor. Run it on the desired chart
and set the broker's UTC offset in hours. It exports closed bars to
`MQL5/Files/GoldAI_<symbol>.csv`. Correct timestamps if the broker changed its
offset during the period. The script never submits orders. See
[architecture](docs/architecture.md) for details.
