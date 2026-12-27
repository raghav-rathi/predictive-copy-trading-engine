# carry_funding_ewma_forecast — Calibration (batch 78)

## Question
Can a causal EWMA (halflife 24h) of hourly basket funding
(BTC/ETH/HYPE mean) forecast the next-24h mean basket funding
better than the naive trailing-24h mean — the input a smoothed
carry gate would need (batch 77: above-gate regimes persist a
median 1.0h, so a raw-rate gate cannot work; a forecast/smoothed
rate is the candidate fix)? Constant default rate 1.25e-5/hr is
the third benchmark. Per-coin EWMA vs naive is sensitivity only.

## Gate (pre-registered, before running)
PASS iff basket EWMA MAE < basket naive MAE.
Halflife fixed at 24h a priori; NOT tuned after seeing results.

## Method
Funding cache data/funding/{BTC,ETH,HYPE}_1h.csv, window
t in [1773525600000, 1798380000000), aligned on common
timestamps (6904 hours). At each hour i, forecasts of the mean
rate over hours i+1..i+24: (a) EWMA halflife 24h
(alpha = 1-0.5^(1/24), seeded at first rate, causal);
(b) trailing-24h mean (i-23..i); (c) constant 1.25e-5.
Scored (MAE/RMSE/bias, forecast - realized) on all 6857 hours
with full trailing and future windows and contiguous
timestamps. No trades, no costs — forecast audit only.

## Limitations
Overlapping 24h targets: 6857 forecasts are heavily
autocorrelated, so MAE differences have far fewer effective
degrees of freedom than n suggests; no significance claim.
One window, one halflife (by design). Better MAE does not by
itself make a profitable carry gate — entry/exit economics,
spot drag and the gate level still decide that. Basket mean
hides per-coin dispersion (HYPE funding is structurally higher).

Result: PASS — basket EWMA MAE 2.578e-6 < naive 2.652e-6.
See BACKTEST.md.
