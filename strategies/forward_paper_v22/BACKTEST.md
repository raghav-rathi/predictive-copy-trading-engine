# forward_paper_v22 — backtest (batch 80)

OOS day 22 (2026-12-28T14:00Z -> 2026-12-29T14:00Z, run label
--as-of 2026-12-28): 144 bars processed (24/book), 0 closed
fills added, 0 open positions, open MTM $0.00 — a silent day,
no entries filled and nothing carried in. Cost model:
maker-with-adverse-selection-haircut, 9bp round trip, strict
trade-through fills. Book equities unchanged: dow BTC
$9,445.66, ETH $9,581.50, HYPE $9,702.85; hammer BTC
$10,000.00, ETH $9,906.79, HYPE $9,811.78. Watermark advanced
to the 2026-12-29T13:00:00Z bar on all six books.

Cumulative OOS since 2026-12-07: 20 trades, net -$1,551.43,
gross -$1,461.80, fees $89.62, win 10.0%, PF 0.16 (dow: 17
trades net -$1,269.99 PF 0.19; hammer: 3 trades net -$281.43
PF 0.00) — unchanged from day 21.

Verdict: **harness PASS** (idempotent rerun verified: 0 bars,
0 fills, state md5 unchanged; v21 seed read-only, md5
05894f6bc02e9b91c1fe2e38ac325675 before and after). Evidence
unchanged and still poor: cum -$1,551.43 n=20 PF 0.16 win
10.0% after twenty-two OOS days. The in-sample winner book is
not reproducing live; no support for sizing up. Forward ledger
only — not new alpha, nothing double-counted.
