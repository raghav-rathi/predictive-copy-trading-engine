# carry_funding_dispersion — Calibration (batch 70)

## Question
Always-on short-perp carry is usually held as an equal-weight
basket. If cross-coin hourly funding dispersion is large AND
persistent, rotating into the richest coin beats the basket.
How large is the prize, and does dispersion persist long
enough to rotate into it?

## Gate (pre-registered, before running)
PASS iff BOTH: (1) rotation-gain UPPER BOUND (always in the
ex-post best coin minus equal-weight basket APR, before any
rotation costs) >= 2.0pp APR; (2) lag-24h autocorrelation of
the hourly max-min spread >= 0.2.

## Method
Hourly funding for BTC/ETH/HYPE aligned on common timestamps
in the batch-70 window (6,712 hours), $10k/coin always-on
short perp + long spot framing. Spread = max-min hourly rate
across coins, in bp/hr and annualised pp (x8760). Best-coin
share = fraction of hours each coin pays the richest funding.
Autocorrelation uses exact time-lag pairs only.

## Limitations
The rotation gain is an UPPER BOUND: ex-post best coin every
hour, zero perp/spot churn costs, slippage, or borrow frictions
— no causal strategy achieves it. Annualising hourly bp
spreads inflates pp figures; the cash prize is $461/yr per
$10k at the bound. One regime, in-sample; 3 coins only.

Result: FAIL — upper bound 4.61pp clears leg (1), but lag-24h
spread autocorrelation 0.162 misses the 0.2 gate (lag-1h is
0.663: dispersion persists intraday, decays by next day).
