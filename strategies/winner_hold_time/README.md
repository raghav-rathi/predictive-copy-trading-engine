# winner_hold_time (batch 65)

Hold-duration anatomy of the pooled dow+hammer book (window
[1773525600000, 1797256800000), haircut 9bp primary, taker 11bp
sensitivity; pooled 354 trades +$10,555.77 PF 1.60).

Verdict: **FAIL** the pre-registered gate — median hold 14.0h
clears the 4h slow-copy floor, but only 2 buckets with >=20
trades are net-positive (13-24h, 25-72h). Short holds bleed:
<=4h -$5,174 (PF 0.13), 5-12h -$4,348 (PF 0.40); the book is
carried by trades that survive past ~13h. See CALIBRATION.md /
BACKTEST.md.

```bash
python3 strategies/winner_hold_time/run_winner_hold_time.py
python3 -m unittest strategies.winner_hold_time.test_winner_hold_time
```

Paper only, no network in tests or runner (local candle CSVs).
