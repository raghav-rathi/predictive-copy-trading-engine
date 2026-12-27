# forward_paper_v20 — backtest (batch 78)

OOS day 20 (2026-12-26T14:00Z -> 2026-12-27T14:00Z, run label
--as-of 2026-12-26): 144 bars processed (24/book), 1 closed fill
added, 0 open positions. The close: hammer ETH short, entry
$1,573.00 at 2026-12-26T22:00Z, stop exit $1,590.20 at
2026-12-27T08:00Z, gross -$86.09, fees $7.12, net -$93.21.
Cost model: maker-with-adverse-selection-haircut, 9bp round
trip, strict trade-through fills. Book equities: dow BTC
$9,543.63, ETH $9,662.70, HYPE $9,801.67; hammer BTC $10,000.00,
ETH $9,906.79, HYPE $9,811.78. Cumulative OOS since 2026-12-07:
17 trades, net -$1,273.43, gross -$1,199.56, fees $73.87, win
11.8%, PF 0.19 (dow: 14 trades net -$992.00 PF 0.23; hammer: 3
trades net -$281.43 PF 0.00).

Verdict: **harness PASS** (idempotent rerun verified; v19 seed
read-only, md5 unchanged). Evidence deteriorated again: cum
-$1,273.43 n=17 PF 0.19 after twenty OOS days. The in-sample
winner book is not reproducing live; no support for sizing up.
Forward ledger only — not new alpha, nothing double-counted.
