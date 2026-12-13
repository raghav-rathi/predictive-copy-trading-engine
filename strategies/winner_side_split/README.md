# winner_side_split (batch 64)

Long/short decomposition of the registry winners' pooled book
(`day_of_week_effect` + `hammer` × BTC/ETH/HYPE): is the edge
two-sided or one direction carrying the other? Reruns the
pooled book exactly as `winner_coin_split` (window
[1773525600000, 1797170400000), maker-haircut 9bp RT primary,
taker 11bp sensitivity), then partitions the **same** closed
trades per side, per (slug, side), and leave-one-side-out.
Diagnostic partition — never double-counted; no side-only
reruns (they would not decompose this book).

Verdict: **PASS** the pre-registered gate (both pooled sides
positive AND each slug has a ≥30-trade positive side) —
longs +$5,401.64, shorts +$5,451.96. But the balance is
compositional: dow is carried by Thursday shorts (+$6,145,
85% of dow net) and hammer by longs (+$4,295; shorts −$693
gross-negative). See CALIBRATION.md / BACKTEST.md.

```bash
python3 strategies/winner_side_split/run_winner_side_split.py
python3 -m unittest strategies.winner_side_split.test_winner_side_split
```

Paper only, no network in tests or runner (local candle CSVs).
