# forward_paper_v10 (batch 68)

Forward OOS day 10 for the graduated dow+hammer book: strict
trade-through ALO fills, 9bp maker-haircut round trip, seeded
read-only from v9 state. Day 10 (2026-12-16 14:00 -> 2026-12-17
14:00 UTC) processed 144 bars and closed 3 dow trades (one per
coin) for -$334.06 on the day; 0 open positions. Cumulative OOS:
9 closed trades, net -$363.11, win 22.2%. The forward book is
now clearly negative at n=9 — still small, no longer a scratch.
Paper only; live executor unimplemented.

```bash
python3 strategies/forward_paper_v10/run_forward_paper_v10.py --as-of 2026-12-17
python3 -m unittest discover -s strategies/forward_paper_v10 -t .
```
