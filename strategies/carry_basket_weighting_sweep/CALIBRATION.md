# carry_basket_weighting_sweep — Calibration (batch 80)

## Question
The always-on basket carry (long spot / short perp, collect
funding) has so far been run equal-weight across BTC/ETH/HYPE.
Does tilting the basket — toward coins that recently paid more
funding, or toward coins whose funding is steadier — earn more
than equal weight, once the trading needed to maintain the tilt
is paid for?

## Gate (pre-registered, before running)
PASS iff the best non-equal weighting beats equal-weight net
APR by > 0.5pp, where net APR is after 2%/yr spot drag, one
entry+exit round trip, and 9bp round-trip cost charged on
rebalancing turnover. Threshold fixed before seeing numbers;
not retuned afterwards.

## Method
$30k basket (BTC/ETH/HYPE), delta-neutral funding carry over
window t in [1773525600000, 1798552800000) (2026-03-14T22:00Z
to 2026-12-29T14:00Z exclusive), 6,952 aligned funding hours.
Three weightings, all always-on (never out of market):
- equal: 1/3 per coin throughout.
- funding_proportional: at each monthly (720h) rebalance,
  weights proportional to trailing-30d (720h) mean funding per
  coin, floored at 0, renormalized to sum to 1. If every coin's
  trailing mean is <= 0, fall back to equal weight.
- inverse_volatility: at each monthly rebalance, weights
  proportional to 1 / trailing-30d std of hourly funding
  (ddof=1), renormalized.
No lookahead: the first month runs equal-weight (no trailing
30d exists inside the window yet); the first tilt is set at
hour 720 from hours [0, 720), and so on. Funding income each
hour = sum_coin w_coin x rate_coin x $30k. Gross APR = funding
annualised on $30k over the window. Net APR subtracts 2%/yr
spot drag on the full $30k (always deployed), one 9bp
entry+exit round trip on $30k (maker-haircut primary cost
model), and turnover cost: at each rebalance, one-way turnover
= 0.5 x sum |w_new - w_old| (fraction of basket moved), charged
9bp on the moved notional (close old leg + open new leg).
Reported per scheme: gross APR, net APR before turnover cost,
turnover cost, net APR, cumulative one-way turnover, number of
rebalances, average and final weights, per-coin funding
contribution. An 11bp taker sensitivity on net APR is reported
alongside.

## Limitations
Funding-only accounting: no perp/spot basis PnL, no liquidation
or margin modelling, no spot-acquisition frictions beyond the
2%/yr drag, fills at notional under the bp cost model. Weights
are set from trailing funding only — funding-proportional tilts
chase last month's payer and can concentrate the basket (a coin
floored to 0 drops its hedge entirely); inverse-volatility
ignores funding level entirely. One ~9.5-month funding climate,
~9 monthly rebalances: a weighting edge measured here is one
draw, not a law. Same carry book as prior units — a weighting
robustness check, not new alpha, nothing double-counted.

Result: FAIL — funding_proportional net APR 5.72% vs equal
5.26%, edge +0.46pp, short of the >0.5pp gate
(inverse_volatility 4.95%). See BACKTEST.md (gate above was
fixed first).
