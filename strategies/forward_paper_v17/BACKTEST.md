# forward_paper_v17 — backtest (batch 75)

OOS day 17 (2026-12-23T14:00Z -> 2026-12-24T14:00Z):
144 bars processed (24/book), 2 closed fills added (dow BTC
and dow ETH, combined -$311.77 on the day), 1 open position
(dow HYPE short from $68.183, MTM -$49.28). Book equities:
dow BTC $9,543.63, ETH $9,662.70, HYPE $9,904.34; hammer
BTC/ETH $10,000.00, HYPE $9,811.78. Cumulative OOS since
2026-12-07: 15 trades, net -$1,077.55, gross -$1,014.13,
fees $63.43, win 13.3%, PF 0.22 (dow: 13 trades net -$889.33
PF 0.25; hammer: 2 trades net -$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills,
verified both by in-run probe and a second invocation; v16
seed md5 d6cf7ffa00e27a1835ced652e4a3d8c8 before and after).
Evidence deteriorated again: cum -$1,077.55 n=15 PF 0.22 after
seventeen OOS days, win rate 13.3%. The in-sample winner book
is not reproducing live; no support for sizing up — if
anything the forward evidence now argues the registry winners
are selection artifacts until proven otherwise.
