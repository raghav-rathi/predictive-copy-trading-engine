# forward_paper_v18 — backtest (batch 76)

OOS day 18 (2026-12-24T14:00Z -> 2026-12-25T14:00Z, run label
--as-of 2026-12-24): 144 bars processed (24/book), 1 closed fill
added (dow HYPE short closed, -$102.67 on the day), 0 open
positions. Cost model: maker-with-adverse-selection-haircut,
9bp round trip, strict trade-through fills. Book equities:
dow BTC $9,543.63, ETH $9,662.70, HYPE $9,801.67; hammer
BTC/ETH $10,000.00, HYPE $9,811.78. Cumulative OOS since
2026-12-07: 16 trades, net -$1,180.22, gross -$1,113.48,
fees $66.74, win 12.5%, PF 0.20 (dow: 14 trades net -$992.00
PF 0.23; hammer: 2 trades net -$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills,
verified both by in-run probe and a second invocation; v17
seed md5 56b4e75d65adbf60515d1792a9cbf5a0 before and after).
Evidence deteriorated again: cum -$1,180.22 n=16 PF 0.20 after
eighteen OOS days, win rate 12.5%. The in-sample winner book
is not reproducing live; no support for sizing up. Forward
ledger only — not new alpha, nothing double-counted.
