# carry_funding_drawdown — Calibration (batch 73)

## Question
How deep, and for how long, does the cumulative funding-income
equity curve of always-on carry draw down — i.e. how much cash
buffer / margin headroom must a holder keep against stretches
of negative funding, before any spot-leg price move?

## Gate (pre-registered, before running)
PASS iff the basket's maximum drawdown of cumulative funding
income after a 2%/yr spot-drag sensitivity (drag accrued
hourly on notional) is <= 1.0% of basket notional
(<= $300 on $30k). Fails closed on an empty series.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-73 window t in [1773525600000, 1797948000000),
$10k/coin always-on short perp + long spot collecting funding
when positive (paying when negative). Basket = equal-weight
mean hourly rate ($30k notional for dollars). Equity curve =
cumulative hourly funding income $, starting at $0 (the $0
start counts as the initial peak, so early losses draw down
from zero). Max drawdown = largest peak-to-trough fall of
that curve, in $ and % of notional, with peak/trough times;
longest underwater stretch = longest run of consecutive hours
with equity strictly below its running peak. Repeated after
subtracting spot drag of 2%/yr of notional accrued hourly
(notional * 0.02 / 8760 per hour), per coin and basket.

## Limitations
Funding-income drawdown only: spot/perp basis moves, fees,
borrow, margin calls and liquidation risk are not modelled,
and in practice those — not negative funding — are what force
a carry holder out. The 2%/yr drag is a flat sensitivity, not
a measured spot cost. One regime, in-sample; a future
negative-funding regime could draw down far deeper than
anything in this window.

Result: PASS — basket max drawdown after 2%/yr spot drag
$42.36 = 0.141% of $30k notional (gate <=1.0% / $300);
gross max DD $32.35, longest underwater 600h after drag
(427h gross). Basket APR 7.34%, net +$1,706 gross /
+$1,241 after drag. See BACKTEST.md.
