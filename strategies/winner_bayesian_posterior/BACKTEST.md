# winner_bayesian_posterior — backtest (batch 77)

Window t in [1773525600000, 1798293600000); bars BTC/ETH 6880,
HYPE 6878. Pooled haircut (maker 9bp RT): 364 trades, net
$9,377.23, gross $12,013.67, fees $2,636.44, PF 1.50,
expectancy $25.76, sd $176.40, median -$32.62, win 42.0%,
Sharpe 2.40, maxDD -3.4%. Taker (11bp RT): net $8,760.91,
gross $11,966.62, fees $3,205.72, PF 1.46, expectancy $24.07,
sd $175.55. (Counted print is the dow+hammer re-run extended
1 day from batch 76 — no new closes, identical pooled totals;
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Normal-normal posterior for per-trade expectancy mu, skeptical
prior mean 0, n0 = 50 (prior sd $24.95), sigma $176.40:
(a) in-sample only (n=364, sum $9,377.23): posterior mean
$22.65, sd $8.67, P(mu > 0) 0.9955. (b) in-sample + forward
(n=380, sum $8,197.01 after cum -$1,180.22 at n=16):
posterior mean $19.06, sd $8.51, P(mu > 0) 0.9875. The
forward hole costs 0.8pp of posterior probability and $3.59
of posterior mean. Prior sensitivity for (b): n0=10 mean
$21.02, sd $8.93, P 0.9907; n0=50 mean $19.06, sd $8.51,
P 0.9875; n0=200 mean $14.13, sd $7.32, P 0.9732. Taker
sensitivity (sigma $175.55): (a) mean $21.16, P 0.9929;
(b) mean $17.63, sd $8.47, P 0.9814 — same verdict.

Verdict: **PASS** the pre-registered gate (0.9875 >= 0.95).
Honest read: the pass is mostly arithmetic — 364 in-sample
trades from selected registry winners swamp 16 forward trades
and a 50-trade skeptical prior, so the posterior cannot fall
below 0.95 until far more forward damage accumulates. It
does not answer the selection problem (Bonferroni p~0.75,
batch 62): if the in-sample mean is a selection artifact,
this posterior is confidently wrong. Forward paper remains
the arbiter, no sizing up.
