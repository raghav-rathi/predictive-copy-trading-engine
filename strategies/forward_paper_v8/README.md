# forward_paper_v8 (batch 66)

Forward OOS day 8 for the graduated dow+hammer book: strict
trade-through ALO fills, 9bp maker-haircut round trip, seeded
read-only from v7 state. Day 8 (2026-12-14 14:00 -> 2026-12-15
14:00 UTC) processed 144 bars and closed 0 new trades — a silent
day, no open positions.

Cumulative OOS since 2026-12-07T14:00Z: **6 trades, net -$29.05**
(gross -$1.62, fees $27.42, win 33.3%, PF 0.91) — unchanged from
day 7. Harness gate PASS (idempotent, watermark monotonic).
n=6 settles nothing; forward accumulation remains the arbiter.
See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/forward_paper_v8/run_forward_paper_v8.py --as-of 2026-12-15
python3 -m unittest strategies.forward_paper_v8.test_forward_paper_v8
```

Paper only, no network in tests or runner (local candle CSVs).
