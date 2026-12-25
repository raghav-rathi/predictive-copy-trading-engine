# winner_rolling_sharpe_stability — Calibration (batch 76)

## Question
The pooled dow+hammer full-sample Sharpe (batch 75: 2.42 haircut)
is one number over ~9 months. Was risk-adjusted performance
persistently positive, or did it live in one stretch while other
quarters bled? Rolling-window Sharpe of daily PnL answers that;
batch 67 asked the same of raw expectancy per 60 trades, this
asks it in calendar time with volatility in the denominator.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff >=80% of rolling 90d windows have Sharpe > 0.
FAIL means more than a fifth of quarter-length stretches were
risk-adjusted negative. Fails closed if <30 pooled trades or no
full 90d window. Threshold fixed before any batch-76 run; not
tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Daily PnL = sum of closed-trade
net_pnl by UTC exit date, zero-filled across every UTC calendar
day the window touches (2026-03-14..2026-12-25, 287 days;
first/last partial). Returns on a $30k book; rolling 60d and
90d Sharpe = mean/std (ddof=1) annualised sqrt(365), stepping
1 day; report fraction of windows Sharpe>0, min/median/max.
Diagnostic only, same trades; counted print is the dow+hammer
re-run extended 1 day, not new alpha, and this diagnostic is
not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Overlapping windows are heavily
autocorrelated — the fraction positive is a persistence
description, not 198 independent trials. Sharpe>0 is equivalent
to window mean>0, so the gate is really about sign persistence
of quarterly PnL; the min/median carry the magnitude. Daily PnL
is realised-on-exit, so holding-period risk inside a trade is
invisible. Zero-filled no-trade days damp volatility. The 80%
bar is a judgement call fixed a priori.

Result: PASS — 198/198 (100%) of 90d windows Sharpe>0 vs gate >=80%; min 0.62, median 2.03. See BACKTEST.md.
