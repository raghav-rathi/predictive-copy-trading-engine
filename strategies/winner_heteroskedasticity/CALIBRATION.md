# winner_heteroskedasticity — Calibration (batch 73)

## Question
Is per-trade net PnL variance of the pooled dow+hammer book
stable across calendar months, or does a few high-variance
months dominate the risk (making pooled expectancy / Sharpe /
HAC inference a mixture of unlike regimes)? Batch 72's HAC
correction assumes a single long-run variance; strong
heteroskedasticity across months undermines that reading.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. monthly variance ratio (max/min sample variance of per-trade
   net PnL by UTC exit month, months with n>=15 only) <= 4.0;
2. Brown-Forsythe (median-centred Levene) test across those
   same months gives p >= 0.01.
FAIL means variance is materially unstable across months.
Fails closed if <30 pooled trades or <2 gate-eligible months.
Thresholds fixed before any batch-73 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 72 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797948000000). Per-trade net PnL grouped by
UTC exit month, by coin, and by underlying: n, mean, sample
variance (ddof=1), std, and max/min variance ratio per grouping
(month ratio over n>=15 months for the gate; all months also
reported). Brown-Forsythe: z_ij = |x_ij - median_i|, one-way
ANOVA F on z across gate months; Levene (mean-centred) reported
alongside. F p-values via the regularized incomplete beta
function (continued-fraction implementation, no scipy).
Diagnostic only, same trades; counted print is a re-run of the
winner book extended 1 day, not new alpha.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Monthly cells are small (n~15-50), so
variance estimates are noisy and the ratio is upward-biased by
selection of max/min; the 4.0 threshold is a materiality bar,
not a significance test — hence pairing with Brown-Forsythe.
PnL magnitudes scale with equity, so later months mechanically
carry larger dollar variance. Overlapping/clustered trades
violate the independence the F-test assumes; p is approximate.

Result: PASS — monthly variance ratio 3.37 (max 2026-08 /
min 2026-03, 10 gate months) vs gate <= 4.0, Brown-Forsythe
F=0.44 df=(9,351) p=0.913 vs gate >= 0.01. See BACKTEST.md.
