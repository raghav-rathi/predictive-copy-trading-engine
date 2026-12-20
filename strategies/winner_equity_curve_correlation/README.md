# winner_equity_curve_correlation (batch 71)

FAIL narrowly — rolling 30d daily-PnL correlation median
+0.094 (gate <=0.30) but 11.0% of 246 windows have rho>0.5
(gate <=10%), p90 +0.659. Batch 68's +0.114 point estimate is
the typical state, not a constant; cumulative-curve rho +0.718
is the tautological number not to use.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_equity_curve_correlation/run_winner_equity_curve_correlation.py
python3 -m unittest discover -s strategies/winner_equity_curve_correlation -t .
```

Paper only, no network in tests or runner (local CSVs).
