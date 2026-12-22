# carry_funding_monthly_seasonality — Calibration (batch 73)

## Question
Is always-on funding-carry income spread across the calendar
year, or does it depend on one season (so a holder who starts
in the wrong month collects little while still carrying spot /
margin risk)?

## Gate (pre-registered, before running)
PASS iff the basket's full-month funding APR spread
(max monthly APR − min monthly APR, over full calendar months
Apr–Nov only) is <= 6.0 percentage points. Partial months
(Mar, from 2026-03-14T22:00Z, and Dec, to 2026-12-22T14:00Z
exclusive) are reported and flagged but excluded from the
gate. Fails closed if total net income <= 0 or fewer than two
Apr–Nov months are present.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-73 window t in [1773525600000, 1797948000000),
$10k/coin always-on short perp + long spot collecting funding
when positive (paying when negative). Basket = equal-weight
mean hourly rate ($30k notional for dollars). Month = UTC
calendar month of the hour-open timestamp. Per month and coin
(and basket): hour count vs calendar-month hours (partial
flag if short), mean hourly rate, monthly APR (mean * 8760),
net income $, share of total net income, positive-hour share.
Gate statistic: basket Apr–Nov monthly-APR max − min.

## Limitations
Funding only — spot-leg drag, fees, borrow and liquidation
risk are not modelled. Monthly APR annualizes one month's
mean rate; it is not a forecast for that month next year.
One partial year, one regime, in-sample: calendar seasonality
in crypto funding, if any, is confounded with the specific
2026 path (a single observation per month). Shares of net can
exceed 100% in principle when negative months offset.

Result: FAIL — basket full-month (Apr–Nov) APR spread 8.30pp
(Apr 1.28% to Aug 9.57%; gate <=6.0pp); partial Mar 5.21%
and Dec 7.94% excluded. Basket APR 7.34%, net +$1,706 on
$30k. See BACKTEST.md.
