# carry_funding_level_regimes — Calibration (batch 71)

## Question
Does the funding level persist — trailing-7d mean funding
predicting next-7d realised funding (size carry up when
funding is rich) — or mean-revert (rich funding is about to
vanish, so chasing it buys the top)?

## Gate (pre-registered, before running)
PASS iff BOTH on the basket: (1) top-quintile minus
bottom-quintile forward-7d funding APR spread >= 2.0pp;
(2) forward APR ordered Q5 > Q3 > Q1 (persistence, not a
single-quintile fluke).

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-71 window; basket = equal-weight mean rate.
Sampled every 24h: trailing = mean of the prior 168h
(strictly past), forward = mean of the next 168h; samples
require exact hourly contiguity across both spans. Quintile
is causal/expanding: each sample ranked against strictly
prior trailing values only (first 30 samples unassigned), so
no future data enters the cutoffs. Forward windows of
adjacent daily samples overlap 6/7 — sample counts overstate
independent observations.

## Limitations
Funding only — spot-leg drag, fees and liquidation risk not
modelled; a persistence premium is not net of the cost of
scaling the spot+perp legs. Overlapping forward windows
inflate n. One regime, in-sample; quintile means hide
within-quintile dispersion (medians/negative share in
results.json).

Result: FAIL — basket Q5-Q1 forward spread 1.87pp (gate
>=2.0pp) and Q5 8.3% <= Q3 8.4%; BTC/ETH spreads
3.51/3.18pp, HYPE 0.29pp.
