# forward_paper_v19 — backtest (batch 77)

OOS day 19 (2026-12-25T14:00Z -> 2026-12-26T14:00Z, run label
--as-of 2026-12-25): 144 bars processed (24/book), 0 closed fills
added, 0 open positions — a silent day. Cost model:
maker-with-adverse-selection-haircut, 9bp round trip, strict
trade-through fills. Book equities unchanged: dow BTC $9,543.63,
ETH $9,662.70, HYPE $9,801.67; hammer BTC/ETH $10,000.00, HYPE
$9,811.78. Cumulative OOS since 2026-12-07: 16 trades, net
-$1,180.22, gross -$1,113.48, fees $66.74, win 12.5%, PF 0.20
(dow: 14 trades net -$992.00 PF 0.23; hammer: 2 trades net
-$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun verified; v18 seed
read-only). Evidence unchanged: cum -$1,180.22 n=16 PF 0.20 after
nineteen OOS days. The in-sample winner book is not reproducing
live; no support for sizing up. Forward ledger only — not new
alpha, nothing double-counted.
