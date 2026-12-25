# carry_funding_weekday_profile — Calibration (batch 76)

## Question
Batch 69 found weekend funding pays ~93% of weekday funding.
Is there a finer UTC-weekday structure in carry funding APR
(e.g. a reliably dead Sunday or rich Monday) large enough to
be worth timing entries/exits around, or is the weekday
profile flat within noise?

## Gate (pre-registered, before running)
PASS iff basket weekday APR spread (max minus min over
Mon..Sun, basket = mean hourly funding rate across
BTC/ETH/HYPE annualised) <= 3.0 percentage points.
PASS means no weekday effect worth timing; keep carry
always-on. FAIL means a weekday spread large enough to
investigate timing. Threshold fixed before any batch-76
run; not tuned after.

## Method
Hourly funding, window t in [1773525600000, 1798207200000)
(2026-03-14T22:00Z to 2026-12-25T14:00Z exclusive), aligned on
common timestamps, grouped by UTC weekday of the hour-open.
Per coin and basket: mean hourly rate annualised to APR
(x8760) by weekday, hour counts, max-min spread. Kruskal-Wallis
H across the 7 weekday groups on hourly basket rate (manual
rank implementation with tie correction; chi-square p-value via
scipy when available) as a secondary, non-gating statistic.
Always-on carry accounting ($10k/coin); funding-income
diagnostic only, spot leg/costs not modelled.

## Limitations
Hourly funding is strongly autocorrelated (half-life ~5.9h,
batch 74), so Kruskal-Wallis p-values overstate significance —
the APR spread, not the p-value, is the gate. Weekday cells
share the same ~9-month regime; a spread could reflect a few
extreme weeks landing on one weekday rather than a calendar
effect. UTC weekday, not local/session weekday.

Result: PASS — basket weekday APR spread 1.47pp vs gate <= 3.0pp. See BACKTEST.md.
