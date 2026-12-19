# winner_pf_stability — backtest (batch 70)

Window t in [1773525600000, 1797688800000); bars BTC/ETH 6712,
HYPE 6710. Pooled haircut: 358 trades, net $10,113.48, gross
$12,718.08, fees $2,604.59, PF 1.56, expectancy $28.25, win
42.7%, Sharpe 2.60, maxDD -3.4%. Taker: net $9,495.76, PF 1.52.
(The Dec 18->19 extension closed 1 new winner trade, net
-$59.90 vs the batch-69 print of 357 trades / $10,173.38 —
re-run of registry winners, NOT new alpha.)

Haircut rolling PF (60-trade windows, step 10, exit order,
30 windows): median 1.39, p10 1.11, min 0.81, 90.0% of
windows PF > 1. Exit-order quarters: Q1 PF 2.09 (+$4,010),
Q2 1.37 (+$1,737), Q3 1.27 (+$1,329), Q4 1.65 (+$3,037) —
no dead quarter. PF ex-top-5 wins: 1.35 (net $6,282.41 after
removing $3,831.08). Taker near-identical (median 1.35, p10
1.08, min 0.79, 90.0% > 1; ex-top-5 PF 1.31).

Verdict: **PASS** both legs. Honest read: PF > 1 is not one
lucky stretch — every quarter clears 1.27 and even deleting
the five biggest wins leaves PF 1.35. But the windows overlap
(step 10 < 60; neighbours share 50/60 trades), so 90% is a
smoothness statement, not 27-of-30 independent confirmations;
and batch 62's Bonferroni/selection caveats on the pooled
print itself are untouched by this diagnostic. The min window
(0.81) shows a real soft patch exists in-stream.
