# winner_winsorization — Calibration (batch 73)

## Question
Batch 68 found winner PnL concentrated (top-10 trades = 63% of
net). Does pooled dow+hammer expectancy survive winsorizing
per-trade net PnL — clipping the tails instead of letting a
handful of large wins carry the mean — or is the edge only in
the extreme right tail?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book after winsorizing
per-trade net PnL at the 5%/95% percentiles (clip, not trim):
1. winsorized expectancy (mean clipped net PnL) > 0;
2. winsorized profit factor (clipped gross wins / |clipped
   gross losses|) >= 1.10.
FAIL means the apparent edge does not survive tail clipping at
5%. Fails closed if <30 pooled trades. Thresholds fixed before
any batch-73 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 72 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797948000000). For pooled and per-underlying
per-trade net PnL: raw expectancy/PF/net, winsorized at
1%/99% and 5%/95% (percentiles by linear interpolation, values
clipped to the percentile bounds), and the trimmed variants
(trades outside the bounds dropped) for comparison. Clip bounds
and counts clipped/dropped reported. Diagnostic only, same
trades; counted print is a re-run of the winner book extended
1 day, not new alpha.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — winsorized survival does NOT undo
selection). Winsorizing PnL in dollars mixes equity-scale
effects across the window. PF after clipping is a constructed
statistic, not a tradeable book: real fills keep their tails,
so a PASS says the mean is not purely tail-carried, not that
clipped returns are achievable. Percentile bounds estimated
in-sample.

Result: PASS — 5%/95% winsorized expectancy +$18.14 vs gate
> 0, winsorized PF 1.36 vs gate >= 1.10 (raw $27.02 / 1.53).
See BACKTEST.md.
