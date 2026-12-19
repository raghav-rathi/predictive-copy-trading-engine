# carry_negative_funding_episodes — Calibration (batch 70)

## Question
Always-on short-perp carry pays funding whenever hourly rates
go negative. Is that bleed bounded — rare hours, shallow
depth, no deeply negative weeks — or does headline APR hide
painful clustered bleed?

## Gate (pre-registered, before running)
PASS iff BOTH: (1) basket share of negative-funding hours
<= 20%; (2) worst basket 7-day (168h) rolling funding APR
>= -2%.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-70 window (6,712 hours), $10k/coin always-on short
perp + long spot. Basket = equal-weight mean hourly rate
($30k notional for dollar figures). Episodes are consecutive
negative hours (time gaps break runs). Cumulative drag =
sum of negative rates, as pp contribution to overall APR and
in dollars. Worst 7d = minimum 168h rolling mean, annualised.

## Limitations
Basket dollars net coins against each other each hour; gross
per-leg bleed is larger (reported in BACKTEST.md). Funding
only — spot drag, fees, and liquidation risk are separate
batches. One regime, in-sample.

Result: FAIL — negative share 9.3% clears leg (1), but worst
7d rolling basket APR -5.21% breaches the -2% floor.
