# forward_paper_v7 (batch 65)

Forward OOS day 7 for the graduated dow+hammer book: strict
trade-through ALO fills, 9bp maker-haircut round trip, seeded
read-only from v6 state. Day 7 (2026-12-13 14:00 -> 2026-12-14
14:00 UTC) processed 144 bars and closed 3 new dow trades.

Cumulative OOS since 2026-12-07T14:00Z: **6 trades, net -$29.05**
(gross -$1.62, fees $27.42, win 33.3%) — the first negative
cumulative print; day 7 alone gave back the +$170.51. Harness
gate PASS (idempotent, watermark monotonic). n=6 settles
nothing; forward accumulation remains the arbiter. See
CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v7/run_forward_paper_v7.py
python3 -m unittest strategies.forward_paper_v7.test_forward_paper_v7
```

Paper only, no network in tests or runner (local candle CSVs).
