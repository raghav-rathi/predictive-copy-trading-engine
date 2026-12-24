# winner_omega_ratio — Calibration (batch 75)

## Question
Profit factor is Omega at a zero hurdle. Does the pooled
dow+hammer book still clear positive per-trade hurdles — ~5bp
($5 on $10k notional) and ~20bp ($20) — once the whole PnL
distribution, not just its mean, is weighed against the hurdle?
Batch 74 showed the median trade loses; Omega at a hurdle is the
fee question stated distributionally.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. Omega($5) >= 1.15;
2. Omega($20) >= 0.85.
FAIL means the distribution does not clear even modest hurdles.
Fails closed if <30 pooled trades. Thresholds fixed before any
batch-75 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 74 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798120800000). Omega(t) =
E[max(x-t,0)] / E[max(t-x,0)] for t in {$0,$5,$10,$20}, pooled
and per underlying, plus gain-to-pain (net / gross losses).
Diagnostic only, same trades; counted print is the dow+hammer
re-run extended 1 day, not new alpha, and this diagnostic is
not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). Dollar hurdles mix equity-scale effects
across the window and assume ~$10k notional per trade. Omega
summarises the realised sample; it says nothing about whether
future trades clear the same hurdles. The 1.15 / 0.85 bars are
judgement calls fixed a priori.

Result: PASS — Omega($5) 1.391 vs gate >= 1.15, Omega($20) 1.098 vs gate >= 0.85. See BACKTEST.md.
