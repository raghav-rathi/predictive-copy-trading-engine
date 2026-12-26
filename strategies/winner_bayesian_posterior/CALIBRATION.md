# winner_bayesian_posterior — Calibration (batch 77)

## Question
Forward OOS (forward_paper_v18, OOS day 18) stands at cumulative
net -$1,180.22 over n=16 closed trades. Under a normal-normal
conjugate model for per-trade expectancy mu with a skeptical
prior (mean 0, prior effective sample size n0 = 50, prior sd =
sigma/sqrt(n0) with sigma the in-sample per-trade sd), what is
the posterior for mu after (a) the in-sample trades only and
(b) in-sample plus the forward aggregate — posterior mean, sd,
and P(mu > 0)? How sensitive is (b) to n0 in {10, 50, 200}?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff P(mu > 0) >= 0.95 after the forward update (case b) at
n0 = 50. FAIL means that, even crediting the full in-sample
record against a mildly skeptical prior, the forward evidence
leaves more than 5% posterior mass on non-positive expectancy.
Fails closed if <30 pooled in-sample trades. Threshold fixed
before any batch-77 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
winner_forward_power (cascade_filter_v2 configs, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798293600000). sigma is the pooled in-sample
per-trade net PnL sd (ddof=1), treated as known. Conjugate
update: posterior mean = (n0*0 + sum) / (n0 + n_data), posterior
sd = sigma/sqrt(n0 + n_data), P(mu > 0) = Phi(mean/sd). Case
(a): sum/n_data = in-sample pooled net/trades. Case (b): adds
the forward aggregate (n=16, cum -$1,180.2206699729713) as data
with the same sigma. Prior sensitivity repeats case (b) at
n0 in {10, 50, 200}. Taker sensitivity recomputes sigma and the
in-sample sum from the taker book; the forward aggregate is
unchanged. Diagnostic only, same trades; the counted print is
the dow+hammer re-run extended 1 day, not new alpha, and this
diagnostic is not double-counted as independent capital.

## Limitations
Normal likelihood with plug-in sigma; per-trade PnL is skewed
with a negative median, so tail probabilities are approximate.
The in-sample trades come from selected registry winners
(selection caveat, Bonferroni p~0.75 from batch 62 stands), so
case (a) — and to a lesser extent (b) — overstates the evidence
for mu > 0; the skeptical prior only partly offsets selection.
Trades treated as iid; forward trades get the in-sample sigma
despite possible regime/scale differences.

Result: PASS — P(mu > 0) 0.9875 >= 0.95 after forward update
at n0 = 50. See BACKTEST.md.
