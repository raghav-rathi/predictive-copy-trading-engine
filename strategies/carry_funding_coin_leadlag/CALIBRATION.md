# carry_funding_coin_leadlag — Calibration (batch 71)

## Question
Do funding changes in one coin lead another's by hours —
a tradeable signal for rotating carry toward the coin whose
funding is about to rise — or is cross-coin funding
co-movement purely contemporaneous (common shocks, no lead)?

## Gate (pre-registered, before running)
PASS iff some pair (BTC->ETH, BTC->HYPE, ETH->HYPE) shows
rho >= 0.20 at some nonzero lag in -24..+24h (positive lag =
first coin leads; negative lag = second coin leads, equally
tradeable in reverse). Contemporaneous rho does not count.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-71 window. Series differenced (hourly funding
changes; gaps produce no observation) so level persistence
does not manufacture correlation. Pearson cross-correlation
corr(x[t], y[t+lag]) for lag -24..+24h, exact-timestamp
pairs. 49 lags x 3 pairs = 147 correlations: the max is
selection-biased upward, hence the 0.20 bar rather than a
significance test on the max.

## Limitations
Linear correlation of changes only — nonlinear / regime-
conditional leads are invisible here. Funding changes are
noisy and mostly tiny; even a real rho=0.2 lead needs a
cost model (spot+perp rotation churn, fees, drag — not
modelled) before it is a trade. One regime, in-sample.

Result: FAIL — best lagged rho 0.056 (ETH->HYPE @+4h) vs
0.20 gate; contemporaneous BTC-ETH 0.219, others ~0.
