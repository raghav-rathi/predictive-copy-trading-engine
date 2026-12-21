# carry_funding_hour_of_day — Calibration (batch 72)

## Question
Is always-on funding-carry income spread evenly across the
24 UTC hours of the day, or concentrated in a few hours (so a
holder must be awake / liquid / margined at specific times —
e.g. around US session opens — to actually collect it)?

## Gate (pre-registered, before running)
PASS iff the basket's best 4 UTC hours (by total funding
income in that hour slot) contribute <= 30% of total net
funding income over the window. Uniform income would give
4/24 = 16.7%. Fails closed if total net income <= 0.

## Method
Hourly funding BTC/ETH/HYPE aligned on common timestamps in
the batch-72 window t in [1773525600000, 1797861600000),
$10k/coin always-on short perp + long spot collecting
funding when positive (paying when negative). Basket =
equal-weight mean hourly rate ($30k notional for dollars).
Hour slot = UTC hour of the hour-open timestamp. Per slot:
count, mean hourly rate, slot APR (mean * 8760), APR
contribution (mean * 365, i.e. that slot's slice of annual
income; contributions sum to total APR when slots are
balanced). Concentration: best-4 / worst-4 slot shares of
total net income, per coin and basket. Uniformity:
Kruskal-Wallis H across the 24 hour groups (numpy ranks,
tie-corrected, chi-square df=23 p-value via regularized
incomplete gamma; no scipy).

## Limitations
Funding only — spot-leg drag, fees, borrow and liquidation
risk are not modelled. Hourly rates are strongly serially
correlated, so Kruskal-Wallis p-values (which assume
independent observations) are optimistic; treat H as a
descriptive uniformity index, not clean inference. One
regime, in-sample; an hour pattern that existed need not
persist, and trading only the best hours would incur entry/
exit costs this accounting ignores. Shares of net can exceed
100% in principle when negative slots offset.

Result: PASS — basket best-4 hours (02/05/16/14Z) = 17.5% of
net funding income (gate <=30%, uniform 16.7%); worst-4
16.0%; Kruskal-Wallis H=17.0, df=23, p=0.81. See BACKTEST.md.
