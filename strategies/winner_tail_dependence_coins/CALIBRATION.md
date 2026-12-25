# winner_tail_dependence_coins — Calibration (batch 76)

## Question
Batch 63/67 showed all three coins contribute positively, but
diversification fails if the coins' bad days coincide. Do BTC,
ETH and HYPE worst days cluster — i.e. is the pooled book's
diversification thinnest exactly in the tail?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff the maximum pairwise joint worst-decile rate
<= 2x the independence expectation (<=0.02 of days, vs 0.01
under independence). FAIL means at least one coin pair shares
worst-decile days more than twice as often as independence
predicts. Fails closed if <30 pooled trades. Threshold fixed
before any batch-76 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 75 (cascade_filter_v2 configs, use_funding=False; haircut
9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798207200000). Daily PnL by coin = pooled
dow+hammer closed trades split by coin, sum of net_pnl by UTC
exit date, zero-filled across every UTC calendar day the window
touches (2026-03-14..2026-12-25, 287 days; first/last partial).
A coin's worst-decile day is daily PnL <= its 10th percentile
(linear interpolation). Per pair: joint worst-decile days/rate,
independence expectation 0.01, empirical tail-dependence ratio
(joint/0.01), plus the product of empirical marginal rates
(ties at the threshold can move a marginal off 0.10) and
conditional rates. Diagnostic only, same trades; counted print
is the dow+hammer re-run extended 1 day, not new alpha, and
this diagnostic is not double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands). ~287 days means the independence
expectation is ~2.9 joint days per pair — small counts, wide
sampling noise; the ratio is descriptive, not a significance
test. Zero-filled no-trade days put mass at 0 in each coin's
daily distribution; if a coin's 10th percentile lands in that
mass, its marginal worst rate exceeds 0.10 (reported, and the
marginal-product ratio is shown alongside). Decile tails are
mild tails — this says nothing about joint crash days beyond
the decile. The 2x bar is a judgement call fixed a priori.

Result: FAIL — max joint worst-decile rate 0.0557 (BTC-ETH, 5.57x independence) vs gate <=0.02. See BACKTEST.md.
