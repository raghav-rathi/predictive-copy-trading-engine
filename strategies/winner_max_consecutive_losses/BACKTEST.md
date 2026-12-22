# winner_max_consecutive_losses — backtest (batch 73)

Window t in [1773525600000, 1797948000000); bars BTC/ETH 6784,
HYPE 6782. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 72 — no new
closes in the extra day, print identical; NOT new alpha.)

Streaks (haircut, exit order, net<0 losing, zero = non-loss;
208 losers / 153 winners / 0 zeros pooled): longest losing
streak 17 trades, which is also the worst-drawdown streak,
-$1,700.28. 14 losing streaks reached 5+ (63 losing streaks
total). Cumulative equity fell from a $5,247.58 pre-streak
peak to $3,547.30; regaining the peak took 45 further
trades over 39.3 days. Longest winning streak 7 trades
(+$1,777.98), 5 winning streaks of 5+.

Split: dow longest losing streak 15 (-$1,355.16, 8 streaks
>=5, recovery 29 trades / 35.0 days), longest win 8
(+$1,225.07). Hammer longest losing streak 7 (-$599.91, 4
streaks >=5) and it never recovered to its $4,347.13
pre-streak peak within the window (streak-end equity
$3,747.22, final hammer net $3,541.34); longest win 4
(+$1,097.49). Taker: pooled 17 / -$1,727.36, recovery 46
trades / 39.3 days.

Verdict: **FAIL** the pre-registered gate on both legs
(17 > 10 trades; $1,700.28 > $1,500). Honest read: with a
42.4% win rate and the serial correlation batch 71 measured
(lag1 +0.381), long losing streaks are the book's normal
texture, not an anomaly — 5+ streaks happened 14 times, and
the worst cost ~2.8% of a $60k book and ~6 weeks to earn
back. Anyone running this book must pre-commit to sitting
through 17 straight losers. Selection caveat stands:
Bonferroni p~0.75 (batch 62); forward paper remains the
arbiter.
