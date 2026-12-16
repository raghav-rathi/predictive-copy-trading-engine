# carry_funding_autocorrelation (batch 67)

Hourly funding-rate autocorrelation (lags 1/6/24/72/168h),
24h sign persistence, and mean funding APR per coin,
window 6,640h. Measurement only — no trades, no PnL.

Verdict: **PASS** — lag-24 autocorrelation > 0.3 on BTC
(0.401) and ETH (0.386), 24h sign persistence > 0.6 on
all three coins (0.868-0.906). HYPE fails the
autocorrelation leg (0.151) despite the highest mean APR
(9.70%): it pays more and predicts less. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/carry_funding_autocorrelation/run_carry_funding_autocorrelation.py
python3 -m unittest strategies.carry_funding_autocorrelation.test_carry_funding_autocorrelation
```

Paper only, no network in tests or runner (local funding CSVs).
