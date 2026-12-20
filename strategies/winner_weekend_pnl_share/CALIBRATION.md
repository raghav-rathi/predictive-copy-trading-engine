# winner_weekend_pnl_share — Calibration (batch 71)

## Question
Is the pooled dow+hammer book a weekday-only phenomenon? What
share of trades, net PnL and expectancy is realised on UTC
Saturday/Sunday exits vs weekday exits?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff ALL: (1) weekend trades > 0; (2) weekend expectancy
>= $0/trade; (3) weekend share of pooled trades within
[15%, 40%] (calendar weekend is 2/7 = 28.6% of days; the band
allows calendar mechanics but rejects a book that barely trades
or only trades weekends). Fails closed if no trades.

## Method
Same pooled closed trades as batch 70 (window extended 1 day).
Bucket by UTC weekday of exit_t (Mon=0..Sun=6; weekend >=5).
Report per-bucket trades/net/gross/fees/expectancy/win%/PF and
shares of trades and of net; full per-weekday table; splits by
underlying and by coin. Taker sensitivity, gate on haircut.

## Mechanical vs economic (stated a priori)
day_of_week_effect enters Mon/Thu 00:00 UTC and timed-exits
Tue/Fri 00:00 UTC with a 30-bar max hold, so dow weekend exits
are mechanically ~impossible (only a stop path could differ,
and entries are Mon/Thu). Pooled weekend = hammer weekend by
construction. The economic question is therefore hammer-only
weekend expectancy/share, reported separately; the pooled gate
will partly measure calendar construction, not edge decay —
that confound is the finding if the share leg fails.

## Limitations
Exit-day attribution (a Fri-entry trade exiting Sat counts as
weekend). Net-share is unstable if total net is small. In-sample
registry winners; selection caveat inherited. Weekend crypto
liquidity/funding not modelled beyond the cost model.

Result: FAIL — weekend expectancy +$3.65 passes, but weekend trade share 7.5% is below the 15% band floor, exactly the mechanical dow confound flagged above (dow weekend trades = 0; hammer-only weekend share 22.3%, expectancy +$3.65 vs $36.63 weekday).
