# winner_omega_ratio — backtest (batch 75)

Window t in [1773525600000, 1798120800000); bars BTC/ETH 6832,
HYPE 6830. Pooled haircut (maker 9bp RT): 363 trades, net
$9,495.55, gross $12,128.16, fees $2,632.61, PF 1.51,
expectancy $26.16, win 42.1%, Sharpe 2.42, maxDD -3.4%.
Taker (11bp RT): net $8,879.22, PF 1.47. (Counted print is the
dow+hammer re-run extended 1 day from batch 74 — 2 new closes
lost -$259.61; NOT new alpha. This diagnostic is on the same
trades and is not double-counted.)

Haircut Omega: pooled Omega0 1.511, Omega5 1.391, Omega10
1.283, Omega20 1.098, gain-to-pain 0.511. Dow: 1.491 / 1.370 /
1.261 / 1.074, gain-to-pain 0.491. Hammer: 1.548 / 1.431 /
1.325 / 1.142, gain-to-pain 0.548. Taker pooled Omega5 1.355,
Omega20 1.070 — still clears both bars.

Verdict: **PASS** the pre-registered gate. Honest read: the
in-sample distribution clears positive hurdles distributionally,
not just on average — consistent with batch 63's 47bp cost
breakeven. But batch 74's median trade still loses, and Omega
is a statement about this realised sample of selected winners.
Selection caveat stands: Bonferroni p~0.75
(batch 62), forward paper (cum -$1,077.55, n=15, PF 0.22 after
OOS day 17) remains the arbiter, no sizing up.
