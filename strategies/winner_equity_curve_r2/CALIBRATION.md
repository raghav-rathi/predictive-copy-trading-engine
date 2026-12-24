# winner_equity_curve_r2 — Calibration (batch 75)

## Question
Is the pooled dow+hammer cumulative PnL a steady ramp or a few
lucky steps? Batch 67 found expectancy halved first-to-final
window and batch 71 found serial correlation — both bend the
line. R^2 and the K-ratio measure the bend directly.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. equity-curve R^2 >= 0.85;
2. K-ratio >= 1.0.
FAIL means the curve is too step-like to read as a steady edge.
Fails closed if <30 pooled trades. Thresholds fixed before any
batch-75 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 74 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798120800000). Trades ordered by exit_t;
cumulative net PnL regressed on trade index (OLS). K-ratio =
slope / (SE_slope * sqrt(n)) (Kestner). Pooled and per
underlying. Diagnostic only, same trades; counted print is the
dow+hammer re-run extended 1 day, not new alpha, not
double-counted.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Trade-index time ignores calendar gaps
and concurrency (max 5 open, batch 66). R^2 on a cumulative
series is mechanically high for any trending sample — the 0.85
bar is a judgement call, and a PASS would not undo selection.

Result: PASS — pooled R^2 0.922 vs gate >= 0.85, K 3.43 vs gate >= 1.0; dow alone R^2 0.720 would fail. See BACKTEST.md.
