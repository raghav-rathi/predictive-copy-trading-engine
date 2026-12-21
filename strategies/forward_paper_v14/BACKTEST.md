# forward_paper_v14 — backtest (batch 72)

OOS day 14 (2026-12-20T14:00Z -> 2026-12-21T14:00Z):
144 bars processed (24/book), 3 closed fills added — one dow
close per coin, all losses (BTC equity $9,713.94, ETH $9,804.17,
HYPE $9,904.34); hammer silent. 0 open positions, open MTM
$0.00. Cumulative OOS since 2026-12-07: 13 trades, net
-$765.78, gross -$711.85, fees $53.93, win 15.4%, PF 0.28
(dow: 11 trades net -$577.55 PF 0.34; hammer: 2 trades net
-$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills,
verified both by in-run probe and a second invocation; v13 seed
md5 f55c7fb07a3fc9d56c82edbad525805e before and after).
Evidence deteriorated: day 14 cost -$340.17 across 3 closes,
cum -$765.78 n=13 PF 0.28. Fourteen OOS days give no support
for sizing up; n is still small, but every OOS week so far has
lost money — the in-sample winner book is not reproducing live.
