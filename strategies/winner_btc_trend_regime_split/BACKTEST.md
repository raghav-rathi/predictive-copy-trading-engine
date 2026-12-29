# winner_btc_trend_regime_split — backtest (batch 80)

Window t in [1773525600000, 1798552800000); bars BTC/ETH 6952,
HYPE 6950. Pooled haircut (maker 9bp RT): 368 trades, net
$8,863.40, gross $11,528.36, fees $2,664.95, PF 1.46,
expectancy $24.09, win 41.6%, Sharpe 2.26, maxDD -3.4%.
Taker (11bp RT): net $8,246.11, gross $11,486.32, fees
$3,240.21, PF 1.42, expectancy $22.41. (Counted print is the
dow+hammer re-run extended 1 day from batch 79 — identical
368 trades / $8,863.40: the extra day closed no new trades.
NOT new alpha. This diagnostic is on the same trades and is
not double-counted.)

Haircut by BTC regime at entry (trailing-30d BTC return):
up (>+5%): 122 trades, win 36.1%, net $673.27, PF 1.10,
expectancy $5.52. Down (<-5%): 110 trades, win 40.9%, net
$2,598.82, PF 1.41, expectancy $23.63. Flat (reported, not
gated): 100 trades, win 41.0%, net $1,870.73, PF 1.37,
expectancy $18.71. Unknown (first 30 days, no lookback in
cache; reported, not gated): 36 trades, win 63.9%, net
$3,720.58, PF 4.83, expectancy $103.35. Taker sensitivity:
up $3.79, down $22.23, flat $16.64, unknown $102.07
expectancy — same signs.

Verdict: **PASS** the pre-registered gate (up and down both
positive expectancy, >=30 trades each). Honest read: the pass
is lopsided — the book earns ~4x more per trade in down
regimes than up, and up-regime PF 1.10 ($5.52/trade, $3.79 at
taker) is within noise of zero; this book is effectively
counter-trend. Worse, the excluded unknown bucket is 42% of
total net on 10% of trades, so the gate certifies the weaker
90% of the book. Against batch 63 (trend_regime_gate FAIL,
EMA200 alignment not shared): the pooled book does earn in
both directions, but that does not resurrect a trend gate —
if anything it says up-regime trades are the ones to cut,
which is the opposite conditioning. In-sample selected book
that forward paper contradicts. Diagnostic only; no sizing
implication.
