# GoldAI research agent

Run the bounded agent on synthetic prices from the project directory.

```powershell
python -m pip install -e .
python -m goldai.cli agent
python -m goldai.cli agent --help
python -m goldai.cli agent --csv prices.csv --cycles 3 --train-bars 120 --test-bars 40 --report runs/gold.csv-report.json
python -m goldai.cli agent --csv prices.csv --watch --poll-seconds 30
```

The agent compares moving-average strategies with a logistic model trained on
past returns and volatility. Each cycle fits the model on the first 65% of a
rolling training window. The remaining 35% selects a candidate using return
minus drawdown, requiring at least two validation trades and positive score.
The selected candidate is frozen for the next unseen test window. If no
candidate qualifies, the agent stays in cash. Later cycles may use earlier
test data once it has become historical.

The report includes all validation trials, chosen parameters, unseen results,
simulated trades, and the final close signal. Windows start flat and positions
are closed at their end. The signal is informational and is never sent to a broker.
The simulated risk budget is 0.5% per position with a 25% exposure cap. A
5% portfolio drawdown threshold halts the simulation at a bar close. Gaps and
fees can cause losses beyond the threshold.

The agent runs a finite number of historical cycles and exits. It does not
monitor a live market, connect to MT5, place orders, or guarantee profits.
With `--watch`, it polls the supplied CSV for changes and runs research on each
new snapshot. Reports include a content hash in the filename. Use `--max-runs`
to limit successful runs, or press Ctrl+C to stop. The CSV must be updated by
an external data source. The included MT5 exporter currently produces a snapshot
when run manually. Watch mode does not submit orders.
Synthetic data is for smoke testing only. Realistic evaluation needs reliable
historical data, spreads, slippage, contract specifications, and separate
forward testing. Do not repeatedly tune against the same held-out periods.
