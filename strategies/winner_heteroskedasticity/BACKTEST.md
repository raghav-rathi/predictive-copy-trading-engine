# winner_heteroskedasticity — backtest (batch 73)

Window t in [1773525600000, 1797948000000); bars BTC/ETH 6784,
HYPE 6782. Pooled haircut (maker 9bp RT): 361 trades, net
$9,755.16, gross $12,375.81, fees $2,620.65, PF 1.53,
expectancy $27.02, win 42.4%, Sharpe 2.50, maxDD -3.4%.
Taker (11bp RT): net $9,138.02, PF 1.49. (Same pooled
dow+hammer book re-run extended 1 day from batch 72 — no new
closes, print identical; NOT new alpha.)

Haircut per-trade net PnL variance by UTC exit month (all 10
months n>=15, n=17–46): monthly std $126.61 (2026-03, n=17)
to $232.55 (2026-08, n=37), variance ratio max/min 3.37.
Brown-Forsythe F=0.44, df=(9,351), p=0.913; Levene (mean)
F=0.81, p=0.603 — no detectable dispersion difference across
months. By coin variance ratio 1.78 (ETH/BTC), by underlying
1.50 (hammer/dow). Taker sensitivity: ratio 3.35,
Brown-Forsythe p=0.919. Monthly means still swing
(-$12.01 in 2026-05 to +$78.35 in 2026-03) — it is the mean,
not the variance, that moves month to month.

Verdict: **PASS** the pre-registered gate (ratio 3.37 <= 4.0
and Brown-Forsythe p 0.91 >= 0.01). Honest read: variance
stability is the weakest form of robustness — monthly cells
are small, the ratio's max/min selection inflates it, and a
3.4x variance spread is not nothing even if the F-test cannot
reject. It does say batch 72's pooled HAC variance is not
mixing wildly unlike regimes. None of this undoes selection:
Bonferroni p~0.75 (batch 62) stands, forward paper (cum
-$765.78, n=13) remains the arbiter, no sizing up.
