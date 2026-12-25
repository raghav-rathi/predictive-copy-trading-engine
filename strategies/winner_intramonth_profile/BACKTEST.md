# winner_intramonth_profile — backtest (batch 76)

Window t in [1773525600000, 1798207200000); bars BTC/ETH 6856,
HYPE 6854. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, win 42.0%, Sharpe 2.40, maxDD -3.4%.
Taker (11bp RT): net $8,760.91, gross $11,966.62, fees
$3,205.72, PF 1.46. (Counted print is the dow+hammer re-run
extended 1 day from batch 75 — 1 new dow close lost -$118.32;
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Haircut by week-of-month (UTC entry day): 1-7 n=88 net
$3,698.14 exp $42.02 share 39.4%; 8-14 n=78 net $3,586.31 exp
$45.98 share 38.2%; 15-21 n=79 net -$128.78 exp -$1.63 share
-1.4%; 22-28 n=85 net $911.41 exp $10.72 share 9.7%; 29-31
n=34 net $1,310.15 exp $38.53 share 14.0%. Terciles: 1-10
n=120 net $5,272.32 (56.2%); 11-20 n=112 net $2,947.69
(31.4%); 21-31 n=132 net $1,157.22 (12.3%). Taker max week
share 40.2%, still 4/5 weeks positive.

Verdict: **PASS** the pre-registered gate (max share 39.4%
<= 50%, 4/5 weeks positive). Honest read: no single week
dominates, but the profile is strongly front-loaded — the
first tercile earns more than the other two combined and
mid-month (15-21) is a dead zone. That is a milder version of
the calendar concentration already known on weekday/hour axes,
not evidence of a turn-of-month effect worth trading (buckets
are ~9-10 monthly observations, in-sample selected winners).
Selection caveat stands: Bonferroni p~0.75 (batch 62), forward
paper remains the arbiter, no sizing up.
