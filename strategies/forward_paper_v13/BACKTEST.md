# forward_paper_v13 — backtest (batch 71)

OOS day 13 (2026-12-19T14:00Z -> 2026-12-20T14:00Z):
144 bars processed (24/book), 0 closed fills added, 0 open
positions, open MTM $0.00. A silent day: no entries filled, no
exits. Cumulative OOS since 2026-12-07: 10 trades, net
-$425.61, gross -$384.73, fees $40.88, win 20.0%, PF 0.41
(dow: 8 trades net -$237.39 PF 0.56; hammer: 2 trades net
-$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills,
verified both by in-run probe and a second invocation; v12 seed
md5 cf13df3f7b6fbc1346c8f7845de5dff7 before and after).
Evidence state unchanged: n=10, cum -$425.61, PF 0.41. Thirteen
OOS days still give no support for sizing up; n is far too
small for a verdict on dow+hammer either way.
