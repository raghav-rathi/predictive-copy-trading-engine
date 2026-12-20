# winner_win_rate_stability — Calibration (batch 71)

## Question
Is the pooled dow+hammer win rate stable through time, or does
the headline ~43% hide stretches below the breakeven win rate
implied by the payoff ratio — stretches where the book bleeds?

## Gate (pre-registered, haircut 9bp RT, before running)
Breakeven win rate = avg_loss / (avg_win + avg_loss) on pooled
haircut trades (avg win/loss are mean net PnL magnitudes).
PASS iff the minimum rolling 60-trade win rate (step 10,
exit-time order) >= breakeven win rate. Fails closed if <60
trades. PASS means no 60-trade stretch fell below payoff
breakeven; FAIL names the worst stretch.

## Method
Pooled closed trades rerun exactly as batch 70 (cascade_filter_v2
configs, use_funding=False; haircut 9bp RT primary, taker 11bp
sensitivity), window t in [1773525600000, 1797775200000).
Rolling 60/step-10 win rate in exit-time order (min/median/max,
fraction of windows below breakeven and below overall), four
equal-count chronological quarters, per-coin and per-underlying
win rates with payoff/breakeven each. Diagnostic only.

## Limitations
Rolling windows overlap heavily (step 10 on width 60): adjacent
windows share 50 trades, so window count is not independent
evidence and the min is a smoothed worst case. Breakeven uses
full-sample avg win/loss, itself in-sample and skewed by the
right tail (top-10 trades ~63% of net, batch 68). Registry-
winner selection caveat applies throughout.

Result: FAIL narrowly — min rolling-60 win rate 31.7% vs
breakeven 32.3%; 1/30 overlapping windows below breakeven,
all quarters net-positive. See BACKTEST.md.
