# forward_paper_v11 — backtest (batch 69)

OOS day 11 (2026-12-17T14:00Z -> 2026-12-18T14:00Z):
144 bars processed (24/book), 0 closed fills added, 1 open
position: hammer HYPE short entry $63.97, qty 52.6983,
entry 2026-12-18T00:00Z, MTM +$29.30 at last close.
Cumulative OOS since 2026-12-07: 9 trades, net -$363.11,
gross -$325.29, fees $37.82, win 22.2%, PF 0.45.

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills;
v10 seed md5 4eff5ff8bb5119abe3fe24e4c526b86a before and
after). Evidence state unchanged: n=9, cum -$363.11. The open
hammer short is the first hammer position of the OOS window
to survive a day boundary; its exit will be trade #10.
