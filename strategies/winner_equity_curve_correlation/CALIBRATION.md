# winner_equity_curve_correlation — Calibration (batch 71)

## Question
Batch 68 found dow-vs-hammer daily realised-PnL Pearson +0.114
(union days). Is that low correlation stable, or a full-sample
average hiding regimes where the books move together?
(Correlating the two CUMULATIVE equity curves is near-
tautological — both trend up in-sample — so it is reported
only as a do-not-use contrast, never gated.)

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH on rolling 30-calendar-day Pearson correlations
of daily realised PnL: (1) median rolling rho <= 0.30;
(2) share of windows with rho > 0.50 <= 10%. Fails closed if
fewer than 30 rolling windows. Rationale: diversification that
only holds on average but breaks in >10% of months is not
diversification an operator can size on.

## Method
Same pooled closed trades as batch 70 (window extended 1 day).
Daily net PnL per underlying by UTC exit date, reindexed to
every calendar day from first to last exit date, zero-filled
on inactive days (differs from batch 68's union-day sample —
both full-sample numbers reported for contrast). Rolling 30d
Pearson, full windows only, NaN (zero-variance) dropped and
counted. Distribution: n, median, mean, p10/p25/p75/p90,
min/max, share rho>0.5, share rho<0, share |rho|<0.3. Also
both-active-days Pearson and cumulative-curve Pearson (labelled
tautological). Taker sensitivity, gate on haircut.

## Limitations
Zero-filled inactive days mechanically depress correlation
(non-overlapping exit calendars, batch 68: both active only
36/158 union days) — rolling rho partly measures calendar
overlap, not return co-movement. Overlapping 30d windows are
autocorrelated; window shares are descriptive, not independent
trials. In-sample registry winners; selection caveat inherited.

Result: FAIL narrowly — median rolling rho 0.094 passes (gate <=0.30) but 11.0% of windows have rho>0.5 (gate <=10%); p90 rho 0.659.
