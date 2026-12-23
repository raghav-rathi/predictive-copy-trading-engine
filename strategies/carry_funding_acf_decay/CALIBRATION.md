# carry_funding_acf_decay — Calibration (batch 74)

## Question
How persistent is the funding-rate level? If hourly funding
autocorrelates strongly at 24h+ lags with a long half-life,
today's carry APR is informative about next week's — position
sizing and deployment gates can condition on the current
level. If funding decorrelates within hours, the level is
nearly uninformative and carry is a take-the-average trade.

## Gate (pre-registered, before running)
PASS iff BOTH hold for the equal-weight basket funding level:
lag-24h autocorrelation >= 0.30 AND half-life >= 12h
(half-life = first lag where ACF crosses 0.5; ">168h" if it
never crosses within the sampled lags counts as >= 12h).
The gate is not tuned after seeing the numbers; either
verdict is reported as-is.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-74 window t in [1773525600000, 1798034400000),
always-on short perp + long spot, $10k/coin accounting
context. Basket level = equal-weight mean hourly rate.
Autocorrelation at lags 1, 6, 12, 24, 48, 72, 168h per coin
and basket: Pearson correlation of the lagged pairs
(x[:-lag], x[lag:]) on the aligned hourly grid. Half-life:
linear interpolation between the sampled lags bracketing
ACF = 0.5 (lag 0 anchored at ACF 1.0); reported as >168h
(null) if ACF stays above 0.5 through lag 168. Per-coin and
basket mean funding APR for context.

## Limitations
Funding-income diagnostic only: the spot leg, basis MTM,
fees, borrow, margin and liquidation risk are not modelled.
ACF of levels over one regime mixes slow regime drift with
true short-horizon persistence — a high lag-168 ACF may just
say the window had a high-funding half and a low-funding
half. Interpolation between sparse sampled lags (72h to
168h) is coarse. In-sample, one regime.

Result: FAIL — basket lag-24 ACF 0.375 clears >= 0.30, but
basket half-life 5.9h misses >= 12h (BTC 9.1h, ETH 8.8h,
HYPE 2.4h) over 6,808 aligned hours. Basket APR 7.34%.
Two-speed decay: fast through 0.5, shallow persistent tail.
See BACKTEST.md.
