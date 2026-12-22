# winner_trade_duration — Calibration (batch 73)

## Question
Is the pooled dow+hammer winner book's edge just a duration
artifact — i.e. does net PnL per trade mechanically scale with
how long trades are held, so "expectancy" is really payment for
time in market (funding/overnight exposure) rather than signal?
How long are trades held, by underlying/coin/side, and how does
expectancy vary across hold-time buckets?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff |Pearson corr(duration_hours, net_pnl)| <= 0.20 on the
pooled book. PASS means duration explains at most ~4% of
per-trade PnL variance — the edge is not a duration artifact.
FAIL means hold time materially drives PnL and expectancy must
be read per unit time / exposure, not per trade. Fails closed
if <30 pooled trades. Threshold fixed before any batch-73 run;
not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 72 (cascade_filter_v2 configs verbatim, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797948000000), coins BTC/ETH/HYPE. Duration =
(exit_t - entry_t) in hours. Distribution (mean/median/p10/p90/
max) pooled and by underlying, coin and side. Pearson and
Spearman (average ranks for ties) correlation of duration vs
net PnL, pooled and per underlying. Expectancy (mean net),
trade count, total net and win rate by duration bucket:
<=4h, 4-12h, 12-24h, 24-72h, >72h (upper edge inclusive).
Diagnostic only, same trades; re-run is not new alpha.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — passing this gate does NOT undo
selection). Correlation is linear (Pearson) / monotone
(Spearman) only; bucket expectancy can reveal non-monotone
patterns the gate misses. Duration is partly determined by
exit rules (stops/targets), so it is endogenous to PnL — a
correlation need not mean time itself pays. PnL magnitudes
scale with equity/notional, confounding duration with size
across coins. Forward paper remains the arbiter.

Result: FAIL — pooled haircut Pearson corr(duration, net)
+0.466 (Spearman +0.627) vs gate |corr| <= 0.20. Dow +0.587,
hammer +0.469. See BACKTEST.md.
