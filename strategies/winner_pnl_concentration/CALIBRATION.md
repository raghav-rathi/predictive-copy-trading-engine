# winner_pnl_concentration — Calibration (batch 68)

## Question
Batch 67 showed the top decile of pooled dow+hammer trades is
143% of net. How concentrated is the book in its very best
trades — would removing a handful of trades erase the edge?
This is the leave-one-out question (batch 62: top-10 = 59% of
net) made into a full Lorenz-style curve on the extended window.

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH: (1) top-10 trades contribute <= 50% of pooled
net; (2) at least 20 trades are needed (best-first) to reach
50% of pooled net. Fails closed if pooled net <= 0.

## Method
Sort pooled closed trades by net PnL descending; cumulative
share of pooled net at top 1/5/10/20/35/50 trades and top
1/5/10/25% of trades; trades-to-50%/100% of net; Gini and
Herfindahl (HHI) over positive-PnL trades only (shares of gross
wins); net after removing top 5/10/20 trades. Diagnostic on the
same pooled book — never double-counted. Taker 11bp sensitivity
reported, gate on haircut only.

## Limitations
Ex-post sorting: the curve describes fragility, it is not a
filter (you cannot know the top trades in advance). Shares of a
net that is itself the sum of wins minus losses can exceed 100%.

Result: **FAIL** — top-10 share 63.0% (>50%), trades-to-half 8
(<20), pooled haircut net $10,173.38 / 357 trades. Ex-top-10
net +$3,768.67; Gini(wins) 0.458. See BACKTEST.md.
