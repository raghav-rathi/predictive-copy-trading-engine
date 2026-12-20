# winner_pnl_autocorrelation (batch 71)

FAIL — pooled lag-1 autocorrelation of per-trade net PnL is
+0.381 (gate |rho| <= 0.15 at lags 1/2/3/5/10), sign runs 126
vs 176 expected (z=-5.43). Entirely a dow effect (lag1 +0.438;
hammer max |rho| 0.117, runs p=0.90), and largely mechanical:
same weekday signal across 3 coins exits adjacently. Kills iid
standard errors for dow; does not by itself justify a streak
overlay.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_pnl_autocorrelation/run_winner_pnl_autocorrelation.py
python3 -m unittest discover -s strategies/winner_pnl_autocorrelation -t .
```

Paper only, no network in tests or runner (local CSVs).
