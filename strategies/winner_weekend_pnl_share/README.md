# winner_weekend_pnl_share (batch 71)

FAIL — weekend exits are 27 trades (7.5%, gate band 15-40%),
net $98.57 (1.0% of pooled net), expectancy $3.65 vs $30.26
weekday. Dow contributes zero weekend trades by construction;
hammer-only weekend expectancy is $3.65 vs $36.63 weekday, so
the book is a weekday phenomenon mechanically AND economically.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_weekend_pnl_share/run_winner_weekend_pnl_share.py
python3 -m unittest discover -s strategies/winner_weekend_pnl_share -t .
```

Paper only, no network in tests or runner (local CSVs).
