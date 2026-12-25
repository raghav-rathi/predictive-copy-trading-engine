# winner_trade_spacing — Calibration (batch 76)

## Question
Are pooled dow+hammer entries spread roughly like a Poisson
process (inter-arrival CV = 1), or excessively bursty/clustered?
Clustered entries are not independent bets — effective sample
size is below the trade count, compounding batch 71's PnL
autocorrelation (lag1 +0.38) — and long dead stretches question
how often the edge is actually on.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff pooled entry-gap CV (std/mean of inter-arrival hours
between sorted pooled entry_t) <= 1.20. FAIL means entries are
excessively bursty relative to Poisson. Fails closed if <30
pooled trades or CV undefined. Threshold fixed before any
batch-76 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Inter-arrival hours pooled, per
underlying and per coin: mean / median / std / CV, burstiness
B = (CV-1)/(CV+1), share of gaps <1h and >7d, min/max gap.
Diagnostic only, same trades; counted print is the dow+hammer
re-run extended 1 day, not new alpha, and this diagnostic is
not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Pooling 2 underlyings x 3 coins
mechanically creates near-simultaneous entries (same bar, same
coin, both books), inflating CV vs any single book — the
per-underlying and per-coin splits are the cleaner read, the
pooled gate is deliberately the strict one. Entry spacing says
nothing about PnL correlation of overlapping holds. The 1.20
bar is a judgement call fixed a priori.

Result: FAIL — pooled CV 1.379 vs gate <= 1.20 (B = 0.159). See BACKTEST.md.
