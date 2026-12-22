# winner_var_es — Calibration (batch 73)

## Question
How fat is the left tail of the pooled dow+hammer winner book?
What are historical (empirical) Value-at-Risk and Expected
Shortfall per trade and per day at 95% and 99% — i.e. how bad
are the worst 5%/1% of trades and days, in dollars, against a
~$60k book?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff per-trade ES95 <= $300 AND daily VaR99 <= $600
($600 = 1% of a $60k book). PASS means the average worst-5%
trade loses at most $300 and only 1% of days lose more than
1% of book equity. FAIL means tail losses are larger than
that budget. Fails closed if <30 pooled trades. Thresholds
fixed before any batch-73 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 72 (cascade_filter_v2 configs verbatim, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797948000000), coins BTC/ETH/HYPE.
Loss-positive convention: loss = -net_pnl, so VaR/ES are
reported as positive dollar loss amounts (a negative VaR would
mean even the tail quantile was profitable). Historical VaR at
level a = empirical a-quantile of losses (numpy linear
interpolation); ES = mean of losses >= VaR. Per-trade VaR/ES
at 95/99% pooled and per underlying. Daily-aggregated PnL:
net PnL summed by UTC exit day over first-to-last exit day,
zero-PnL calendar days included; daily VaR/ES 95/99 pooled
(and per underlying for context). Diagnostic only, same
trades; re-run is not new alpha.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — passing this gate does NOT undo
selection). Historical VaR/ES assumes the past loss
distribution repeats; with n~360 trades the 99% tail is ~4
observations and very noisy, and no regime/out-of-sample tail
is captured. Daily aggregation by exit day mixes trades opened
on different days and ignores intraday/open-position risk.
Dollar tails scale with equity/notional. Forward paper
remains the arbiter.

Result: PASS — pooled haircut per-trade ES95 $133.10 (gate
<= $300) and daily VaR99 $384.70 (gate <= $600). See
BACKTEST.md.
