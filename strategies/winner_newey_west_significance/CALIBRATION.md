# winner_newey_west_significance — Calibration (batch 72)

## Question
Batch 71 found pooled per-trade net PnL serially correlated
(lag1 rho +0.381 pooled, +0.438 dow), so the naive iid t-stat on
expectancy overstates significance. Does mean per-trade net PnL
of the pooled dow+hammer book survive a heteroskedasticity- and
autocorrelation-consistent (HAC) standard error?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff the pooled Newey-West HAC t-stat for mean per-trade net
PnL, at the automatic bandwidth L = floor(4*(n/100)^(2/9))
(Bartlett kernel), is >= 2.0. PASS means expectancy remains
nominally significant after correcting SEs for the dependence
batch 71 measured. FAIL means it does not — the iid t-stat was
flattering the book. Fails closed if <30 pooled trades.
Threshold fixed before any batch-72 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 71 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797861600000). Sort by exit_t (ties: entry_t,
underlying, coin). For pooled and per-underlying series:
naive iid SE = s/sqrt(n) (s = sample std, ddof=1) and t;
Newey-West long-run variance LRV = gamma_0 + 2*sum_{j=1..L}
(1 - j/(L+1)) * gamma_j with gamma_j the lag-j autocovariance
(1/n divisor), HAC SE = sqrt(LRV/n), t = mean/SE, two-sided
normal p. Bandwidths: automatic (above) plus fixed L=5 and
L=10 sensitivity. Effective sample size n_eff = n*gamma_0/LRV
reported. Also daily-aggregated PnL: net PnL summed by UTC
exit day over the calendar span first-to-last exit day
(zero-PnL days included), same iid vs HAC (auto bandwidth)
t-stats on the daily series. Diagnostic only, same trades.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — a HAC t >= 2 does NOT undo selection).
HAC asymptotics with n~360 and clustered, overlapping trades
are approximate; bandwidth choice moves the answer (hence the
L=5/10 sensitivity). Exit-order adjacency is not calendar
adjacency; the daily series partly addresses that but daily
PnL is itself heteroskedastic. PnL magnitudes scale with
equity. Normal p-values, no small-sample correction.

Result: PASS — pooled haircut HAC t +2.24 (auto L=5, p=0.025)
vs gate 2.0; iid t was +2.91, effective n 215/361. Dow alone
HAC t +1.92, hammer +1.85, daily-aggregated +2.18. See
BACKTEST.md.
