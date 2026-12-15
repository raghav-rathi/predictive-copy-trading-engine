# winner_position_overlap (batch 66)

Concurrency/capital anatomy of the pooled dow+hammer book:
exact time-weighted position count and gross entry-notional
exposure over the window (haircut 9bp primary; pooled 354
trades +$10,555.77 PF 1.60).

Verdict: **FAIL** — max concurrency 5 (> 4 gate), though flat
55.2% of the time (gate >= 25%). Mean concurrency 0.87,
time-weighted mean gross notional $6,475 on the $60k base,
max $67,552. The base is mostly idle but the peak needs
nearly all six sub-books. See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_position_overlap/run_winner_position_overlap.py
python3 -m unittest strategies.winner_position_overlap.test_winner_position_overlap
```

Paper only, no network in tests or runner (local candle CSVs).
