# winner_risk_adjusted_daily (batch 69)

PASS but flattering — Sortino 6.03, Calmar 7.16 on zero-filled realised-exit days; gates (>=1) were far too lax for this construction. Report the numbers, discount them: idle days and exit-date bucketing inflate both.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_risk_adjusted_daily/run_winner_risk_adjusted_daily.py
python3 -m unittest discover -s strategies/winner_risk_adjusted_daily -t .
```

Paper only, no network in tests or runner (local CSVs).
