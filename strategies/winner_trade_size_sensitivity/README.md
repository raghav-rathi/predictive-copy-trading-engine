# winner_trade_size_sensitivity (batch 66)

Pooled dow+hammer rerun at 0.5x/1x/2x risk_frac (only field
scaled; haircut 9bp RT) to test size linearity.

Verdict: **FAIL** — 2x net $22,457.02 is +6.37% above linear
(2x $10,555.77), outside the 5% gate; PF deviation -0.016
inside 0.03. Superlinearity is equity-relative compounding of
a net-positive book (mean notional 2.14x at 2x risk), not
capacity decay — but net must not be extrapolated linearly.
No claim about market impact/book depth. See CALIBRATION.md /
BACKTEST.md.

```bash
python3 strategies/winner_trade_size_sensitivity/run_winner_trade_size_sensitivity.py
python3 -m unittest discover -s strategies/winner_trade_size_sensitivity -t .
```

Paper only, no network in tests or runner (local candle CSVs).
