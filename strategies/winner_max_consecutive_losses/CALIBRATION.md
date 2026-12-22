# winner_max_consecutive_losses — Calibration (batch 73)

## Question
What is the worst losing streak the pooled dow+hammer winner
book has actually produced — how many consecutive losing
trades, how much money that streak burned, how often streaks
of 5+ occur, and how long recovery to the pre-streak equity
peak took? (Winning streaks reported for context.)

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff the longest losing streak <= 10 trades AND the worst
losing-streak drawdown <= $1,500. PASS means no historical
streak was either very long or very expensive relative to a
~$60k book. FAIL means streak pain exceeds that budget and
sizing/psychology must plan for worse. Fails closed if <30
pooled trades. Thresholds fixed before any batch-73 run; not
tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 72 (cascade_filter_v2 configs verbatim, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1797948000000), coins BTC/ETH/HYPE. Trades
ordered by exit_t (ties: entry_t, underlying, coin). A losing
trade has net_pnl < 0; a zero-PnL trade counts as a non-loss
and breaks a losing streak (symmetrically, zero breaks a
winning streak, which requires net_pnl > 0). Reported pooled
and per underlying: longest losing streak, worst streak
drawdown (largest -sum of net PnL over any losing streak, in
positive dollars), number of losing streaks >= 5, and recovery
after the worst-drawdown streak — trades and calendar days
from streak end until cumulative equity regains the maximum
reached at or before the streak start (null if never within
the window). Longest winning streak / its PnL / winning
streaks >= 5 for context. Diagnostic only, same trades;
re-run is not new alpha.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — passing this gate does NOT undo
selection). Exit order is not entry order: overlapping trades
can cluster losses by exit timing, and per-underlying streaks
interleave in the pooled book. One historical worst streak is
a single draw — future streaks can exceed it. Dollar drawdown
scales with equity/notional. Forward paper remains the
arbiter.

Result: FAIL — pooled haircut longest losing streak 17 trades
(gate <= 10) with worst streak drawdown $1,700.28 (gate
<= $1,500). See BACKTEST.md.
