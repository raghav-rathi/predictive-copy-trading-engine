# winner_win_rate_stability — backtest (batch 71)

Window t in [1773525600000, 1797775200000); bars BTC/ETH 6736,
HYPE 6734. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(Dec 19->20 extension closed no new trades — identical print
to batch 70, re-run of registry winners, NOT new alpha.)

Haircut: overall win 42.7%, avg win $183.55, avg loss $87.65,
payoff 2.09, breakeven win rate 32.3%. Rolling 60/step-10
(30 overlapping windows): min 31.7%, median 40.0%, max 55.0%,
first 55.0%, last 43.3%; 1/30 windows (3.3%) below breakeven,
56.7% below the overall rate. Worst window trades 50-109
(exit order): 31.7% wins, net -$656.98. Quarters (equal-count,
exit order): Q1 46.7% +$4,010, Q2 40.0% +$1,737, Q3 40.4%
+$1,329, Q4 43.8% +$3,037 — every quarter net-positive, win
rate never below its own breakeven. Per coin: ETH 49.2%
(+$6,211, 61% of net), HYPE 40.2% (+$2,136), BTC 38.8%
(+$1,767). Dow 43.5% (be 32.9%), hammer 41.3% (be 31.3%).
Taker: breakeven 32.9%, same rolling min 31.7%.

Verdict: **FAIL** narrowly — min rolling win rate 31.7% <
breakeven 32.3% (one window of 30, and windows overlap by 50
trades so that is one bad stretch, trades 50-109, not 30
independent draws). Honest read: stability is better than the
FAIL suggests (all quarters green, median window 40%), but
the margin is thin: the book has already lived through a
60-trade stretch that lost money, the headline 42.7% is
front-loaded (first window 55%), and ETH carries the win
rate. Forward OOS so far (20% on n=10) sits below every
in-sample rolling window — small n, wrong direction.
