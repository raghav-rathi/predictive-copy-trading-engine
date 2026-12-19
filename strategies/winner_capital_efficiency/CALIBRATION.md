# winner_capital_efficiency — Calibration (batch 70)

## Question
The pooled dow+hammer book nets ~$10k on $60k of book capital
(6 books x $10k). How much notional churn buys that, and is the
edge per dollar traded comfortably above the cost hurdle, or is
this a high-turnover book grinding a thin bp edge?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) net bp per $ traded notional >= 15bp;
(2) turnover (traded notional / $60k book capital) <= 100x
over the window. Fails closed if there are no trades.

## Method / notional derivation
strategies/backtest.py trade rows carry qty, entry_px, exit_px,
so entry notional = qty*entry_px and exit notional =
qty*exit_px exactly (no estimation). "Traded notional" =
entry+exit legs — both legs actually trade, and this is the
stricter denominator. Cross-check: the harness books
fees_usd = rate_per_side*(entry+exit notional), so
fees/rate must reproduce traded notional (it does, ratio 1.000).
Also: turnover vs $60k, net/gross/fees bp, hold hours,
net per position-day deployed (sum of holds; overlaps
double-count) vs per union-deployed day vs per calendar day,
and time-weighted mean/max concurrent entry notional from an
entry/exit event sweep. Taker sensitivity reported, gate on
haircut only.

## Limitations
Definition-sensitive: entry-leg-only notional halves turnover
and doubles bp. $60k is six independent $10k books, not shared
margin — mean concurrent notional is ~11% of it, so "return on
book capital" is flattered by idle capital while max concurrent
notional can exceed $60k (per-book leverage caps). In-sample
registry winners; bp edge inherits the selection caveat.

Result: PASS narrowly — 17.47bp/traded (gate 15), turnover
96.5x (gate 100x); taker also passes (16.49bp, 96.0x).
