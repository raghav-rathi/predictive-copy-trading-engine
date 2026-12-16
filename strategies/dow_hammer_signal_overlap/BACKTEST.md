# dow_hammer_signal_overlap — backtest (batch 67)

Window t in [1773525600000, 1797429600000); bars BTC/ETH 6640,
HYPE 6638. Pooled book identical to batches 65/66: haircut 354
trades, net $10,555.77, gross $13,144.22, fees $2,588.44,
PF 1.60, expectancy $29.82 (dow 234 +$6,954.54 PF 1.63; hammer
120 +$3,601.24 PF 1.56). Taker net $9,937.10, PF 1.56.

Entry signals: dow 237 signal bars (79/coin, calendar-scheduled),
hammer 135 (BTC 41, ETH 47, HYPE 47), total 372. Same-coin
same-bar overlap: exactly 1 bar (ETH, same-side), 0 opposite-side;
overlap = 0.269% of all entry-signal bars, Jaccard 0.0027
(BTC/HYPE zero overlap). The two signals are effectively
independent at entry — the pooled book is not one bet counted
twice at signal level (hold-level concurrency is a separate
question; batch 66 found max concurrency 5).

Trades (haircut): literal entry_t coincidence with the other
strategy's signal: 4 trades, net -$269.23, expectancy -$67.31,
win rate 25%, PF 0.06, 0 of 4 same-side — vs 350 non-overlapped,
net $10,825.01, expectancy $30.93, PF 1.63. Signal-bar-aligned
(other signal at entry_t-1h, both executing same bar): 2 trades,
both same-side, net +$149.79, expectancy +$74.90, PF inf (no
losers) — vs 352 others expectancy $29.56, PF 1.59. Taker:
literal overlapped expectancy -$68.61 (net -$274.43), aligned
+$71.23. The aligned pair is a subset pattern of the single ETH
overlap bar; counts are tiny either way.

Verdict: **FAIL** on the pre-registered haircut gate — overlap
leg passes trivially (0.269% < 10%) but overlapped-trade
expectancy -$67.31 < $0 (n=4, not vacuous). Honest read: the
FAIL is a 4-trade opposite-side coincidence artifact, not
evidence the signals clash — same-side aligned coincidence is
2-for-2 positive. What the unit actually establishes: entry
signals essentially never coincide (1/372), so no diversification
or double-counting adjustment is needed at signal level, and no
coincidence filter is justified on n=4. In-sample winners,
selection bias stands; no sizing up.
