# winner_newey_west_significance — backtest (batch 72)

Window t in [1773525600000, 1797861600000); bars BTC/ETH 6760,
HYPE 6758. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.51, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 71 — 3 new
closes, net -$358.32 vs batch 71's print; NOT new alpha.)

Haircut inference on mean per-trade net PnL (exit-time order):
pooled iid t +2.91 falls to Newey-West HAC t +2.24 at the
automatic bandwidth L=5 (p=0.025, effective n 215 of 361);
L=10 gives +2.38. Split: dow iid +2.45 -> HAC +1.92 (L=4,
p=0.055, n_eff 147 of 240) — below 2 on its own; hammer iid
+1.61 -> HAC +1.85 (negative autocorrelation, n_eff 158 of
121). Daily-aggregated PnL (278 calendar days, mean
$35.09/day): iid t +2.03, HAC t +2.18 (L=5, p=0.029).
Taker pooled HAC t +2.11 (L=5); taker dow +1.80.

Verdict: **PASS** the pre-registered gate (pooled haircut HAC
t +2.24 >= 2.0). Honest read: the dependence batch 71 found
costs about a quarter of the naive t-stat and ~40% of the
effective sample, but pooled expectancy stays nominally
significant under HAC at both bandwidths and on daily
aggregation. The pooled pass leans on hammer's offsetting
negative autocorrelation — dow alone does not clear t=2 after
correction. None of this undoes selection: Bonferroni p~0.75
(batch 62) stands, and forward paper remains the arbiter.
