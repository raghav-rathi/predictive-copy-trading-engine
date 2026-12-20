# winner_pnl_autocorrelation — Calibration (batch 71)

## Question
Does the pooled dow+hammer per-trade net PnL (exit-time order)
show serial dependence that would justify a streak / recent-PnL
overlay (size up after wins, pause after losses), or is the
sequence consistent with independence?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff ALL pooled lag-1/2/3/5/10 autocorrelations of per-trade
net PnL satisfy |rho| <= 0.15. PASS means: no exploitable serial
dependence at these lags, no streak overlay justified. FAIL
means at least one lag clears 0.15 and deserves scrutiny (not
automatic trading — see limitations). Fails closed if <30 trades.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 70 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797775200000). Sort by exit_t (ties: entry_t,
underlying, coin). Pearson autocorrelation at lags 1,2,3,5,10
with white-noise SE ~1/sqrt(n), z and two-sided normal p.
Sign-run (Wald-Wolfowitz) test on win/loss signs vs independence.
Split dow vs hammer separately. Diagnostic only, same trades.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Trades overlap in time and cluster by
regime/coin, so exit-order adjacency is not calendar adjacency
and independence SEs are optimistic. Five lags x three series =
multiple testing; a lone |rho|>0.15 is a lead, not proof. PnL
magnitudes are heteroskedastic (position size scales with equity).

Result: FAIL — pooled max |rho| 0.381 (lag1, p<0.001) vs gate
0.15; dow lag1 +0.438, hammer clean (max 0.117). Sign runs
126 vs 176.2 expected (z=-5.43). Largely mechanical dow
cross-coin clustering; see BACKTEST.md.
