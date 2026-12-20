# carry_funding_tail_events — Calibration (batch 71)

## Question
Is always-on carry income broadly earned hour by hour, or is
it a tail lottery where a small share of extreme funding
hours pays most of the income (so missing / being forced out
of those hours destroys the return)? Symmetrically, how much
does the negative tail take back?

## Gate (pre-registered, before running)
PASS iff the basket's top-5% of hours contribute <= 50% of
total net funding income over the window.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-71 window, $10k/coin always-on short perp + long
spot. Basket = equal-weight mean hourly rate ($30k notional
for dollar figures). For each series, hours sorted by rate;
top/bottom 1%/5%/10% (k = round(pct*n) hours) sums divided
by total net income (and, for the top, by gross positive
income). Shares of net can exceed 100% in principle when
negative hours offset.

## Limitations
Funding only — spot-leg drag, fees, borrow and liquidation
risk are not modelled. Basket tails net coins hour by hour;
per-coin tails are the gross view. One regime, in-sample;
concentration says nothing about whether tail hours are
predictable in advance.

Result: PASS — basket top-5% hours = 13.7% of net income
(gate <=50%); top-1% 4.7%, top-10% 21.2%, bottom-5% -4.9%.
