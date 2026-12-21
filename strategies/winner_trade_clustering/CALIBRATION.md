# winner_trade_clustering — Calibration (batch 72)

## Question
Are pooled dow+hammer closed trades spread through time, or
does the book arrive in bursts — a few high-count days carrying
most of the net PnL (so the print is really a handful of busy
days, with clustered drawdown / margin / attention demands)?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff the top decile of active UTC days by trade count
(k = ceil(0.10 * active days), ties broken by earlier date)
contributes < 50% of pooled net PnL. FAIL means half or more
of the net came from the busiest tenth of days. Fails closed
if < 30 trades or total net PnL <= 0 (share undefined).

## Method
Pooled closed trades from the registry winners rerun exactly
as batch 71 (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797861600000). Sort by exit_t (ties: entry_t,
underlying, coin). Inter-exit gaps in hours: median, p90,
share of gaps <= 1h / 6h / 24h. Trades per active UTC day
(exit date): mean/median/p90/max and count histogram.
Burstiness B = (std - mean) / (std + mean) of daily counts
over all calendar days from first to last exit inclusive
(zero days included; active-day-only variant also reported).
B < 0 is more regular than Poisson-like, B > 0 burstier.
Split dow vs hammer separately. Diagnostic only, same trades.

## Limitations
In-sample registry winners (selection caveat, Bonferroni
p~0.75 from batch 62 stands). Exit-time clustering partly
mechanical: dow fires the same weekday signal across 3 coins
(batch 71 autocorrelation), so same-day multi-exits are built
in. UTC day boundaries are arbitrary. Share-of-net is
unstable when total net is small. Clustering describes when
PnL arrived, not whether bursts are predictable in advance.

Result: PASS — top-decile days (16 of 160 active) = 36.3% of
pooled net (gate <50%); median gap 7.5h, burstiness +0.052.
See BACKTEST.md.
