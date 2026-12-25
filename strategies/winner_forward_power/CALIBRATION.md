# winner_forward_power — Calibration (batch 76)

## Question
Forward OOS (forward_paper_v17, OOS day 17) stands at cumulative
net -$1,077.55 over n=15 closed trades (PF 0.22); a falsification
threshold at n=20 was proposed. If future trades were drawn from
the in-sample pooled dow+hammer per-trade net PnL distribution,
what is the probability the forward book recovers to cumulative
net > 0 by n=20 / 30 / 50, what average $/trade is required to
break even by n=20 / 30, and what power does an n=30 forward
sample have to detect expectancy > 0?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff P(recover to cumulative net > 0 by n=30 | starting
-$1,077.55 at n=15) >= 0.20 under the in-sample bootstrap —
i.e. the book is not yet falsified. FAIL means recovery by n=30
is a <1-in-5 shot even if in-sample expectancy were true.
Fails closed if <30 pooled in-sample trades. Threshold fixed
before any batch-76 run of this unit; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Bootstrap: seeded RNG
(seed 20261225), 50,000 paths, iid resampling with replacement
from pooled in-sample per-trade net PnL; each path starts at the
forward state (n=15, cum -$1,077.55) and adds trades to n=20/30/50.
Reports P(cum > 0) at each horizon, P(ever > 0 by n=50),
cumulative quantiles, required average $/trade to break even by
n=20/30/50, and detection power at n=30 (fresh 30-trade samples:
P(mean > 0) and P(one-sided t > t_crit(df=29, 5%))). Diagnostic
only, same trades; counted print is the dow+hammer re-run
extended 1 day, not new alpha, and this diagnostic is not
double-counted as independent capital.

## Limitations
Bootstrap assumes future trades are iid draws from the in-sample
distribution of selected registry winners — exactly the
assumption forward evidence is currently contradicting
(selection caveat, Bonferroni p~0.75 from batch 62 stands).
Recovery probabilities are therefore an upper bound under the
in-sample hypothesis, not a forecast. Per-trade PnL mixes
equity-scale effects across the window; no regime, correlation,
or sizing dynamics. The 0.20 bar is a judgement call fixed
a priori.

Result: FAIL — P(recover by n=30) 0.150 vs gate >= 0.20.
See BACKTEST.md.
