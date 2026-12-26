# winner_jarque_bera_normality — backtest (batch 77)

Window t in [1773525600000, 1798293600000); bars BTC/ETH 6880,
HYPE 6878. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, sd $176.40, median -$32.62, win 42.0%,
Sharpe 2.40, maxDD -3.4%. Taker (11bp RT): net $8,760.91,
gross $11,966.62, fees $3,205.72, PF 1.46, expectancy $24.07.
(Counted print is the dow+hammer re-run extended 1 day from
batch 76 — no new closes, identical net; NOT new alpha. This
diagnostic is on the same trades and is not double-counted.)

Shape (haircut, population moments): mean $25.76, sd $176.16,
skewness +1.979, excess kurtosis 6.200, Jarque-Bera 820.48,
p = 6.8e-179. Hill tail index (k = top 10%): gains m=153,
k=15, threshold $422.36, alpha 3.703; losses m=211, k=21,
threshold $125.79, alpha 17.814. Beyond +/-2 sigma
(thresholds +$378.09 / -$326.56): 17 trades above summing
+$9,456.08 = 100.8% of the $9,377.23 net; 0 trades below,
share 0.0%; combined beyond-2-sigma share 100.8% of net.
Taker sensitivity: skew 1.979, excess kurtosis 6.206,
JB 821.83, p = 3.5e-179 — same verdict.

Verdict: **FAIL** the pre-registered gate (p ~ 0 << 0.05,
normality rejected overwhelmingly). Honest read: the
non-normality is entirely one-sided and structural — stops
truncate the left tail (no trade loses more than ~1.85 sigma;
loss Hill alpha 17.8 is thinner than exponential), while the
right tail carries the whole book (17 of 364 trades, 4.7%,
produce more than 100% of net; the other 347 net negative in
aggregate). This is the distributional fingerprint behind
batch 74's median -$31.94 vs mean +$27.02 and the top-10
concentration: expectancy is a right-tail phenomenon, so
mean/sd summaries (Sharpe, Gaussian VaR, iid ruin math)
systematically flatter the typical experience and understate
how long the book can bleed between tail wins. Selection
caveat stands (Bonferroni p~0.75, batch 62); forward paper
remains the arbiter, no sizing up.
