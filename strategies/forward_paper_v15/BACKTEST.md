# forward_paper_v15 — backtest (batch 73)

OOS day 15 (2026-12-21T14:00Z -> 2026-12-22T14:00Z):
144 bars processed (24/book), 0 closed fills added, 0 open
positions, open MTM $0.00 — a silent day; every book equity
unchanged (dow BTC $9,713.94, ETH $9,804.17, HYPE $9,904.34;
hammer BTC/ETH $10,000.00, HYPE $9,811.78). Cumulative OOS
since 2026-12-07: 13 trades, net -$765.78, gross -$711.85,
fees $53.93, win 15.4%, PF 0.28 (dow: 11 trades net -$577.55
PF 0.34; hammer: 2 trades net -$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills,
verified both by in-run probe and a second invocation; v14 seed
md5 11a0d8eefc2a53759870e66b6eea876e before and after).
Evidence unchanged: cum -$765.78 n=13 PF 0.28 after fifteen OOS
days. A silent day neither helps nor hurts; the in-sample winner
book is still not reproducing live, and there is no support for
sizing up.
