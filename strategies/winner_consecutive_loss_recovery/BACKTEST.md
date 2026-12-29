# winner_consecutive_loss_recovery — backtest (batch 80)

Window t in [1773525600000, 1798552800000); bars BTC/ETH 6952,
HYPE 6950. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is
identical to batch 79 — the extra day closed no new trades;
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Haircut streaks: 63 losing streaks in total, max length 17,
14 of length >= 5. Of those, 13 recovered: median recovery 14
trades / 10.9 days after streak end, mean 16.2 trades, worst
45 trades / 39.3 days (the May 11–21 len-17 streak, depth
$1,700.28, recovered Jun 30). Depths of the >= 5 streaks run
$323–$1,990. The 14th is the problem: the final 17 pooled
trades are ALL losses (Dec 14 02:00Z – Dec 28 07:00Z, depth
$1,990.20, the deepest streak in the window), so cumulative
PnL ends $1,990.20 below its pre-streak level with zero trades
left to recover — unrecovered by window end. Taker sensitivity
agrees: same 14 streaks, median 14, same terminal len-17
streak unrecovered (depth $1,990.69).

Max drawdown episode (pooled trade-close cumulative curve):
depth $2,057.28, peak $5,247.58 (2026-05-09) to trough
$3,190.30 (2026-06-02) over 32 trades / 23.7 days; recovered
30 trades / 27.8 days after the trough (2026-06-30), 62 trades
/ 51.4 days peak-to-recovery. Note the terminal streak's
$1,990 depth is nearly as deep as the worst historical DD
episode and is still open-ended.

Verdict: **FAIL** the pre-registered gate — median recovery
(14 <= 30 trades) passes, but one streak >= 5 is unrecovered
at window end. Honest read: historically this book does dig
out of streaks in ~2 weeks of trades, but right now it is in
its joint-longest, deepest losing streak ever, with no
recovery in sight — the same deterioration forward paper shows
(cum -$1,551.43, n=20, batch 79). A median computed over
recovered streaks flatters a book currently inside an
unrecovered one; that is exactly what the second gate leg
exists to catch. Diagnostic only; no sizing implication.
