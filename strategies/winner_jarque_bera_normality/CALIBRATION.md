# winner_jarque_bera_normality — Calibration (batch 77)

## Question
What is the distributional shape of pooled dow+hammer per-trade
net PnL? Mean, sd, skewness, excess kurtosis, Jarque-Bera
statistic and p-value, Hill tail-index estimates for gains and
for losses separately, and what share of net PnL comes from
trades beyond +/-2 sigma?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff Jarque-Bera p-value > 0.05 (normality not rejected at
the 5% level). FAIL means per-trade PnL is significantly
non-normal, so Gaussian risk math (mean/sd-only Sharpe, VaR,
ruin approximations) is not trustworthy for this book. Fails
closed if <30 pooled trades. Threshold fixed before any
batch-77 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 76 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity for the JB statistic),
window t in [1773525600000, 1798293600000). Moments are
population central moments m2/m3/m4: skew = m3/m2^1.5, excess
kurtosis = m4/m2^2 - 3, JB = n/6 * (skew^2 + excess_kurt^2/4),
p-value from chi-square df=2 survival = exp(-JB/2). Hill tail
index: separately on gains (x>0) and on loss magnitudes (|x|,
x<0); k = top 10% order statistics (k = floor(0.10*m) of the
m values in that tail), alpha_hat = k / sum_{i=1..k}
log(y_(i)/y_(k+1)) with y sorted descending (smaller alpha =
heavier tail; alpha <= 2 implies infinite variance in the
Pareto model). Beyond-2-sigma share uses sigma = population sd:
sum of net PnL from trades with x > mean+2*sigma and
x < mean-2*sigma, each as a share of total net. Diagnostic
only, same trades; the counted print is the dow+hammer re-run
extended 1 day, not new alpha, and this diagnostic is not
double-counted as independent capital.

## Limitations
JB is sensitive to the selected-winner in-sample distribution
(selection caveat, Bonferroni p~0.75 from batch 62 stands) and
to dependence between trades (batch 71 autocorrelation), which
the test assumes away; with n in the hundreds it also rejects
for economically small departures. Hill estimates at k=10% are
noisy and threshold-dependent; they describe the empirical tail,
not a proven Pareto law. Per-trade PnL mixes equity-scale
effects and two underlyings/three coins, so shape partly
reflects that mixture. The 0.05 bar is the standard 5% test
level, fixed a priori.

Result: FAIL — JB p-value 6.8e-179 (JB 820.48, skew 1.979, excess kurtosis 6.200) vs gate p > 0.05. See BACKTEST.md.
