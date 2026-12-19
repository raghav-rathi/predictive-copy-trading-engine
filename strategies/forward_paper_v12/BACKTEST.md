# forward_paper_v12 — backtest (batch 70)

OOS day 12 (2026-12-18T14:00Z -> 2026-12-19T14:00Z):
144 bars processed (24/book), 1 closed fill added, 0 open
positions, open MTM $0.00. The close: hammer HYPE short
entry $63.97 (2026-12-17T22:00Z), exit $65.098 stop
(2026-12-18T16:00Z), qty 52.6983, held 18 bars, gross
-$59.44, fees $3.06, net -$62.50.
Cumulative OOS since 2026-12-07: 10 trades, net -$425.61,
gross -$384.73, fees $40.88, win 20.0%, PF 0.41
(dow: 8 trades net -$237.39 PF 0.56; hammer: 2 trades
net -$188.22 PF 0.00).

Verdict: **harness PASS** (idempotent rerun: 0 bars, 0 fills;
v11 seed md5 cf66b10a3a205a5e99d4e763c05df99d before and
after). Evidence state: n=10, cum -$425.61, PF 0.41 — the
forward book keeps bleeding slowly; both hammer OOS trades
lost. Still far too few trades for a verdict on dow+hammer,
but nothing in 12 OOS days supports sizing up.
