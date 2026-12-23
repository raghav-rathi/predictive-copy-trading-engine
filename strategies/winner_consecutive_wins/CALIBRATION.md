# winner_consecutive_wins — Calibration (batch 74)

## Question
Mirror of batch 73 winner_max_consecutive_losses (longest losing
streak 17, worst streak drawdown $1,700 — FAIL). What does the
upside streak anatomy look like: longest winning streak, how
often streaks of 3+/5+ occur, whether one hot streak carries a
large share of pooled net, and how the longest streak compares
with what iid coin-flips at the observed win rate would produce?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. longest pooled win streak >= 8 trades;
2. top win-streak PnL (largest sum of net PnL over any single
   win streak) <= 25% of pooled net.
FAIL means either wins never cluster into a real run, or one
run carries too much of the book. Fails closed if <30 pooled
trades (or pooled net <= 0). Thresholds fixed before any
batch-74 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 73 (cascade_filter_v2 configs verbatim, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798034400000), coins BTC/ETH/HYPE. Trades
ordered by exit_t (ties: entry_t, underlying, coin). A winning
trade has net_pnl > 0; zero/loss breaks a win streak. Reported
pooled and per underlying: longest win streak (trades and PnL),
top win-streak PnL and its share of pooled net, streaks >= 3
and >= 5, total streaks. Expected longest streak under iid:
seeded Monte Carlo simulation (10,000 draws of n Bernoulli
trials at the observed win rate, seed 74; simulation, not an
analytic approximation), mean and p95 reported. Diagnostic
only, same trades; counted print is the dow+hammer re-run
extended 1 day, not new alpha, never double-counted.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — passing this gate does NOT undo
selection). Exit order is not entry order; overlapping trades
cluster by exit timing. The iid benchmark ignores the PnL
autocorrelation found in batch 71 (lag1 +0.38), so exceeding it
is not evidence of skill. One historical longest streak is a
single draw. Forward paper remains the arbiter.

Result: FAIL — longest pooled win streak 7 trades (gate >= 8);
top win-streak PnL $2,126.39 = 21.8% of pooled net (gate
<= 25% passes its leg). See BACKTEST.md.
