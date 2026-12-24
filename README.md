# GoldAI Trading System

An open-source framework for systematic trading research, strategy evaluation, risk management, and MetaTrader 5 integration.

## Project status

**Early development — research and backtesting only.** This project does not promise returns and is not intended for unattended live trading.

## Goals

- Reproducible market-data analysis
- Transparent technical indicators and signal examples
- Risk sizing and portfolio safeguards
- Historical backtesting with explicit assumptions
- Optional MetaTrader 5 integration in a later milestone
- Tests, documentation, and security-first configuration

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m goldai.cli --help
```

Run the included example on synthetic data:

```bash
python -m goldai.cli demo
```

Run tests:

```bash
python -m pytest
```

## Architecture

- `src/goldai/indicators.py`: transparent indicator calculations
- `src/goldai/signals.py`: illustrative signal rules
- `src/goldai/risk.py`: position sizing and risk limits
- `src/goldai/backtest.py`: simple bar-by-bar simulation
- `src/goldai/data.py`: synthetic example data
- `src/goldai/cli.py`: command-line demo

## Safety and limitations

The example strategy is educational, not a recommendation or a profitable strategy. The backtester uses simplified assumptions and does not model all real-world execution effects such as spread changes, slippage, swaps, latency, liquidity, partial fills, or broker-specific rules. Always validate data quality and use out-of-sample testing.

No broker credentials, account identifiers, API keys, or private datasets should be committed. Keep secrets outside the repository and use environment variables or a secrets manager.

Live order placement is intentionally not included in this initial release. Any future execution adapter must default to disabled, require explicit opt-in, enforce hard risk limits, and be tested on a demo account first.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Bug reports, tests, documentation, and carefully scoped improvements are welcome.

## License

MIT — see [LICENSE](LICENSE).
