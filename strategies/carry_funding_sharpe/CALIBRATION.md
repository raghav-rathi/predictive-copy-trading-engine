# carry_funding_sharpe — Calibration (batch 73)

## Question
How steady is daily funding-carry income — what Sharpe and
Sortino ratios does the daily funding-income stream itself
have, per coin and for the basket?

## Gate (pre-registered, before running)
PASS iff the basket's annualized daily funding-income Sharpe
ratio is >= 1.0. Fails closed on fewer than two complete
UTC days or zero daily-income dispersion with non-positive
mean.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-73 window t in [1773525600000, 1797948000000),
$10k/coin always-on short perp + long spot collecting funding
when positive (paying when negative). Basket = equal-weight
mean hourly rate ($30k notional for dollars). Hourly income
is summed into UTC calendar days; partial days at the window
edges (< 24 aligned hours: 2026-03-14 and 2026-12-22) are
excluded from daily statistics and counted. Per coin and
basket over complete days: mean / sample std (ddof=1) /
median / min / max daily income $, % positive days, Sharpe =
mean/std * sqrt(365), Sortino = mean/downside-deviation *
sqrt(365) with downside deviation vs a $0 target over all
complete days (reported as null/infinite if no day is
negative, since the ratio is then undefined, not large).

## Limitations
This is the Sharpe of the funding-income stream alone, NOT a
portfolio Sharpe: spot/perp basis MTM, fees, borrow, margin
and liquidation risk are excluded, and those dominate the
true risk of the trade, so the ratio will look flatteringly
high. Daily funding is serially correlated, so sqrt(365)
annualization overstates independence. One regime, in-sample.

Result: PASS — basket annualized daily funding-income Sharpe
32.80 (gate >=1.0), Sortino 143.32, over 282 complete UTC
days; mean $6.03/day, std $3.51/day, 96.5% positive days.
Basket APR 7.34%. Funding-income Sharpe only, not portfolio
Sharpe. See BACKTEST.md.
