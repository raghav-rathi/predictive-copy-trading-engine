# winner_rolling_sharpe_stability — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, PF 1.46. (Counted print is the
dow+hammer re-run extended 1 day from batch 75 — 1 new close
lost -$118.32; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Daily pooled PnL (UTC exit date, zero-filled, 287 days, 161
active): mean $32.67, std $284.68, best day $2,126.39, worst
-$487.23; full-sample daily Sharpe 2.19 on a $30k book
(sqrt(365)). Rolling haircut: 60d — 228 windows, 98.2%
Sharpe>0, min -0.91 (2026-04-15..2026-06-13, net -$515.08),
median 2.06, max 4.82, last 1.41. 90d — 198 windows, 100%
Sharpe>0, min 0.62 (2026-05-10..2026-08-07, net $694.65),
median 2.03, max 3.25, last 1.52. Taker sensitivity: 90d still
100% positive (min 0.47, median 1.87); 60d 96.9% (min -1.12).

Verdict: **PASS** the pre-registered gate (>=80% of 90d
windows Sharpe>0; actual 100%). Honest read: no quarter-length
stretch of the in-sample book was risk-adjusted negative, and
the median quarter ran at Sharpe ~2 — persistence, not one
hot stretch, though the weakest 60d stretch (mid-Apr to
mid-Jun) did bleed. Overlapping windows are autocorrelated
and Sharpe>0 is sign-of-mean in disguise. Selection caveat
stands: Bonferroni p~0.75 (batch 62), forward paper remains
the arbiter, no sizing up.
