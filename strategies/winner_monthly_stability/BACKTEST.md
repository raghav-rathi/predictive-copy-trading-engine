# winner_monthly_stability — backtest (batch 67)

Window t in [1773525600000, 1797429600000); bars BTC/ETH 6640,
HYPE 6638. Pooled haircut: 354 trades, net $10,555.77, gross
$13,144.22, fees $2,588.44, PF 1.60, expectancy $29.82, win
43.2%, Sharpe 2.73, maxDD -3.4%. Taker: net $9,937.10, PF 1.56.
(No new closed trades vs the batch-66 window despite the extra
day of bars; pooled totals are unchanged.)

Haircut by exit month (UTC): 2026-03 +$1,331.87 (17 trades,
PF 4.48, 12.6% of net), 2026-04 +$2,803.46 (40, PF 3.20,
26.6%), 2026-05 -$492.59 (41, PF 0.80, -4.7%), 2026-06
+$2,222.03 (37, PF 2.60, 21.1%), 2026-07 -$32.00 (42, PF 0.99,
-0.3%), 2026-08 +$426.65 (37, PF 1.18, 4.0%), 2026-09 +$732.19
(46, PF 1.31, 6.9%), 2026-10 +$1,131.06 (38, PF 1.63, 10.7%),
2026-11 +$944.67 (40, PF 1.45, 8.9%), 2026-12 +$1,488.44 (16,
PF 2.88, 14.1%, partial month). All 10 months clear the
10-trade floor (partial Mar/Dec included); 8/10 net-positive.
Taker: same 8/10 positive, max share 27.6% (2026-04).

Verdict: **PASS** — 80% of qualifying months positive (>= 70%
gate) and max month share 26.6% (2026-04, <= 50% gate).
Honest read: not one-month luck, but front-loaded — Mar+Apr+Jun
alone are 60.2% of net, May was a real loser (-$492.59, gross
also negative) and Jul was flat-negative after fees; Aug–Nov
ran at a much thinner $11–30/trade expectancy than the
$60–78/trade of Mar/Apr/Jun. Stability yes, uniform edge no.
