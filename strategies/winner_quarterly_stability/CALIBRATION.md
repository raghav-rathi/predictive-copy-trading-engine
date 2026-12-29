# winner_quarterly_stability — Calibration (batch 80)

## Question
Is the pooled dow+hammer book's expectancy stable across calendar
quarters, or carried by one quarter? Pooled closed trades bucketed
by calendar quarter of EXIT time (UTC): 2026Q1 (partial — window
starts 2026-03-14, so Q1 is only a ~2.5-week stub), 2026Q2, 2026Q3,
2026Q4 (partial — window ends 2026-12-29). Per quarter: trades,
win%, net, PF, expectancy.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff every quarter with >=20 trades has positive expectancy
(haircut). Fails closed if no quarter has >=20 trades. Threshold
fixed before any batch-80 run; not tuned after. The Q1 stub is
gated like any other quarter if it clears 20 trades — flagged as
partial, not hidden or excluded.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_gain_to_pain_ratio (cascade_filter_v2 configs,
use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1798552800000).
Diagnostic only, same trades; the counted print is the dow+hammer
re-run extended 1 day from batch 79, not new alpha, and this
diagnostic is not double-counted.

## Limitations
In-sample selected book (selection caveat, Bonferroni p~0.75 from
batch 62 stands; forward OOS contradicts it) — diagnostic, not new
alpha. Only four quarters, two of them partial stubs (Q1 ~2.5
weeks, Q4 missing its last ~2.5 days), so per-quarter samples are
small and expectancy signs are fragile. Quarter boundaries are
arbitrary calendar cuts, not regime boundaries. Exit-time
bucketing assigns a trade's whole PnL to its exit quarter even if
most of the hold sat in the previous one.

Result: PASS — qualifying quarters Q2/Q3/Q4 all positive expectancy
($38.41/$9.01/$17.33 haircut); Q1 stub 17 trades, ungated. See
BACKTEST.md.
