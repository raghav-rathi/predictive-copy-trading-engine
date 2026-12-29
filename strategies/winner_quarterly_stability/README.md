# winner_quarterly_stability (batch 80)

PASS — every qualifying quarter (Q2/Q3/Q4, >=20 trades) has
positive expectancy (haircut): Q2 $38.41, Q3 $9.01, Q4 $17.33.
2026Q1 is a ~2.5-week partial stub (17 trades, below the gate
floor, expectancy $78.35 — reported, not gated). But expectancy
decayed hard after Q2, which alone is 51% of net. In-sample
selected book; diagnostic, not new alpha.

See CALIBRATION.md (pre-registered gate) / BACKTEST.md.

```bash
python3 strategies/winner_quarterly_stability/run_winner_quarterly_stability.py
python3 -m unittest discover -s strategies/winner_quarterly_stability -t .
```

Paper only, no network in tests or runner (local CSVs).
