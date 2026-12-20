# winner_weekend_pnl_share — backtest (batch 71)

Window t in [1773525600000, 1797775200000); bars BTC/ETH 6736,
HYPE 6734. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(Dec 19->20 extension closed no new trades — identical print
to batch 70; re-run of registry winners, NOT new alpha.)

Haircut weekend (Sat/Sun UTC exits): 27 trades (7.5% of book),
net $98.57 (1.0% of net), expectancy $3.65, win 40.7%, PF 1.07.
Weekday: 331 trades, net $10,014.91, expectancy $30.26, PF 1.61.
By exit day: Mon 118t/-$1,146, Tue 36t/+$4,232, Wed 24t/+$751,
Thu 89t/-$1,747, Fri 64t/+$7,925, Sat 7t/+$457, Sun 20t/-$358.
Taker weekend: net $35.53, expectancy $1.32, PF 1.02.

Mechanical vs economic: dow weekend trades = 0 exactly, as
constructed (Mon/Thu entries, Tue/Fri timed exits). All 27
weekend trades are hammer: 22.3% of hammer's trades but only
2.8% of hammer net — hammer weekend expectancy $3.65 vs
$36.63 on weekdays (94 trades, PF 1.69). By coin, weekend:
BTC 7t/+$116, ETH 14t/-$309 (exp -$22.05), HYPE 6t/+$291.

Verdict: **FAIL** the pre-registered gate — expectancy leg
passes (+$3.65 >= $0), trade-share leg fails (7.5% < 15%
floor). Honest read: the share failure is calendar mechanics,
but the economic content is real and worse than the gate: the
book IS a weekday phenomenon (99.0% of net), and even hammer,
the only book that can trade weekends, earns ~10x less per
weekend trade. Weekend exposure is uncompensated here; n=27
weekend trades is small, in-sample, selection caveat stands.
