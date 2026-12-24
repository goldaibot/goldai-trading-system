# Architecture

The research pipeline reads validated, timezone-aware OHLC bars from CSV or a seeded
synthetic generator. Indicators produce close-time signals. The simulator executes
signals at the next open, sizes long positions within the configured risk and cash
limits, and records equity and trades.

The optional logistic research model uses trailing returns and volatility to predict
next-close direction. It fits on the earlier portion of the data and reports accuracy
on a later holdout. Accuracy alone does not establish profitability. Model outputs
are currently separate from the trading strategy.

The MQL5 export script reads closed bars from the chart and writes CSV to the terminal's
MQL5/Files directory. Set the broker UTC offset correctly for the exported period.
Broker daylight-saving changes require splitting or correcting the data. The script
does not place orders. A future execution adapter requires separate design and demo testing.
