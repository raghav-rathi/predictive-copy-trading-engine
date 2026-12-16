# winner_return_moments — backtest (batch 67)

Window t in [1773525600000, 1797429600000); bars BTC/ETH 6640,
HYPE 6638. Pooled book identical to batches 65/66 (no new closed
trades in the extra day): haircut 354 trades, net $10,555.77,
gross $13,144.22, fees $2,588.44, PF 1.60, expectancy $29.82,
win rate 43.2% (dow 234 trades +$6,954.54 PF 1.63; hammer 120
+$3,601.24 PF 1.56). Taker: net $9,937.10, PF 1.56.

Haircut USD distribution: mean $29.82, median -$27.89, sample std
$177.16, skew +1.96, excess kurtosis 6.11. Quantiles: q1 -$134.19,
q5 -$126.17, q25 -$109.13, q75 $112.77, q95 $366.25, q99 $586.33.
Worst trade -$137.07 (hammer ETH long, stop, entry 2026-09-13);
best +$1,182.80 (hammer ETH long, entry 2026-08-18). Top decile
(36 trades) sums $15,132.48 = 143.4% of net — the rest of the book
nets negative. By underlying: dow skew 1.37 / ex-kurt 1.78 /
median -$24.46; hammer skew 2.52 / ex-kurt 9.21 / median -$39.69
(hammer carries both extremes). Net bp on entry notional: mean
+46.30bp, median -39.40bp, std 301.18bp, skew 2.66, excess
kurtosis 15.08, worst -494.98bp, best +2,597.10bp — in bp terms
the tail is fatter than the USD gate sees (small-notional trades
amplify bp). Taker moments nearly identical (skew 1.96, ex-kurt
6.11, worst -$138.87, top decile 151.0% of net).

Verdict: **PASS** on the pre-registered haircut gate — skew
1.96 >= 0, excess kurtosis 6.11 <= 10, worst -$137.07 >= -$149.09
(-5x expectancy). Honest caveats: the worst-trade leg passes by
only $12.02 (one slightly worse stop flips it); the median trade
loses $27.89, so expectancy is entirely right-tail (top decile
143% of net, consistent with batch 62 leave-one-out FAIL); bp
excess kurtosis 15.08 would fail a bp-denominated version of the
gate. In-sample winners, selection bias stands; no sizing up.
