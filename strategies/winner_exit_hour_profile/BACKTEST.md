# winner_exit_hour_profile — backtest (batch 78)

Window t in [1773525600000, 1798380000000); bars BTC/ETH 6904,
HYPE 6902. Pooled haircut (maker 9bp RT): 365 trades, net
$9,241.23, gross $11,886.72, fees $2,645.49, PF 1.49,
expectancy $25.32, win 41.9%, Sharpe 2.36, maxDD -3.4%.
Taker (11bp RT): net $8,623.90, gross $11,840.60, fees
$3,216.70, PF 1.45, expectancy $23.63. (Counted print is the
dow+hammer re-run extended 1 day from batch 77 — 1 new close,
net -$136.00 vs batch 77; NOT new alpha. This diagnostic is on
the same trades and is not double-counted.)

Exit-hour profile (haircut): max hour 00Z net $10,570.35
(n=65), share 114.4% of pooled net; only 11/24 hours
net-positive, 13 negative, 0 empty. Next hours: 14Z $1,997
(n=29), 16Z $1,590 (n=9), 19Z $762 (n=9), 13Z $749 (n=17);
worst 01Z -$2,019.93 (n=24), 03Z -$1,183, 02Z -$1,128.
Full per-hour table in results.json. Entry-hour sensitivity:
max 00Z $5,669.68 = 61.4% of net (down from batch 65's
79.3% as the window extended), 10/24 positive, 1 empty,
worst 01Z -$463.55. Taker: exit 00Z $10,434.96 = 121.0% of
taker net, 10/24 positive; entry 00Z 60.8%.

Verdict: **FAIL** the pre-registered gate on both legs
(114.4% > 25%; 11 < 12 positive hours). Honest read: exit
concentration is largely mechanical — dow time-exits land at
00Z — but that is the point: the book's entire net is one
exit-hour bucket minus bleed everywhere else (ex-00Z net is
-$1,329). This is the hour-of-day face of the batch-65
entry-hour and batch-76 Thursday concentration. Selection
caveat stands; forward paper remains arbiter, no sizing up.
