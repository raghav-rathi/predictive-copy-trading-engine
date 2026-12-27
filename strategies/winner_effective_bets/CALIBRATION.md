# winner_effective_bets — Calibration (batch 78)

## Question
How many effectively independent bets does the pooled dow+hammer book contain once temporally clustered entries are merged?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff cluster count >= 50% of trade count. Fails closed if <30 pooled trades. Threshold fixed
before any batch-78 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_sprt_forward (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798380000000) (2026-03-14T22:00Z to
2026-12-27T14:00Z excl.; BTC/ETH 6904 bars, HYPE 6902).
Sort pooled trades by entry_t; single-linkage chain-cluster: a trade joins the current cluster iff its entry is within 6h of the previous trade's entry, else starts a new cluster. Report cluster count, trades/cluster distribution (histogram, mean/median/max, singleton share), share of pooled net from the largest cluster (largest by absolute cluster net; signed share), effective bets = 1/sum(share_i^2) with share_i = |cluster net_i|/sum|cluster net|, and cluster-level win rate (clusters net>0) and expectancy (mean cluster net). Sensitivities at 1h and 24h linkage; taker sensitivity for the 6h headline.
Diagnostic only, same trades; the counted print is the
dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
Single-linkage chaining can merge long stretches via stepping-stone entries, so clusters are a lower bound on independence, not true independent bets; 6h is a convention (1h/24h sensitivities shown). Effective bets from absolute net shares conflates size with dependence. In-sample selected winners; forward paper remains arbiter.

Result: FAIL — 169/365 clusters = 46.3% < 50% (effective bets 80.08). See BACKTEST.md.
