# forward_paper_v21 — backtest (batch 79)

OOS day 21 (2026-12-27T14:00Z -> 2026-12-28T14:00Z, run label
--as-of 2026-12-27): 144 bars processed (24/book), 3 closed
fills added, 0 open positions. The closes, all
day_of_week_effect longs entered 2026-12-28T00:00Z and stopped
out: BTC entry $49,260.00, stop exit $48,504.00 at
2026-12-28T03:00Z, gross -$92.59, fees $5.39, net -$97.97;
ETH entry $1,577.90, stop exit $1,557.70 at 2026-12-28T05:00Z,
gross -$75.90, fees $5.30, net -$81.20; HYPE entry $69.222,
stop exit $68.079 at 2026-12-28T07:00Z, gross -$93.76, fees
$5.07, net -$98.82. Cost model: maker-with-adverse-selection-
haircut, 9bp round trip, strict trade-through fills. Book
equities: dow BTC $9,445.66, ETH $9,581.50, HYPE $9,702.85;
hammer BTC $10,000.00, ETH $9,906.79, HYPE $9,811.78.
Cumulative OOS since 2026-12-07: 20 trades, net -$1,551.43,
gross -$1,461.80, fees $89.62, win 10.0%, PF 0.16 (dow: 17
trades net -$1,269.99 PF 0.19; hammer: 3 trades net -$281.43
PF 0.00).

Verdict: **harness PASS** (idempotent rerun verified; v20 seed
read-only, md5 unchanged). Evidence deteriorated again: cum
-$1,551.43 n=20 PF 0.16 win 10.0% after twenty-one OOS days.
The in-sample winner book is not reproducing live; no support
for sizing up. Forward ledger only — not new alpha, nothing
double-counted.
