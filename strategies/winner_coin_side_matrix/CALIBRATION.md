# winner_coin_side_matrix — Calibration (batch 74)

## Question
Batch 63 split the pooled dow+hammer book by coin (3/3 positive)
and batch 64 by side (both positive), but never jointly. Is the
edge broad across the 3 coins x 2 sides matrix, or is one
coin/side cell carrying it while another quietly bleeds?

## Gate (pre-registered, haircut 9bp RT, before running)
PASS iff BOTH hold on the pooled haircut book:
1. at least 4 of the 6 coin x side cells are net-positive;
2. no single cell loses more than 25% of pooled net
   (worst cell net >= -0.25 x pooled net).
FAIL means the joint matrix is narrower than the marginal splits
suggested. Fails closed if <30 pooled trades (or pooled net
<= 0). Thresholds fixed before any batch-74 run; not tuned after.

## Method
Pooled closed trades from the registry winners rerun exactly as
batch 73 (cascade_filter_v2 configs verbatim, use_funding=False;
haircut 9bp RT primary, taker 11bp sensitivity), window t in
[1773525600000, 1798034400000), coins BTC/ETH/HYPE. The backtest
trades frame's `side` values are exactly "long"/"short"
(strategies/backtest.py); values are case-normalized, anything
else counted as unknown and excluded from cells. Per cell
(coin x side): n, net, expectancy, win rate, PF; plus coin
totals, side totals, and pooled. Cells partition the pooled
book. Diagnostic only, same trades; counted print is the
dow+hammer re-run extended 1 day, not new alpha, and cells
must never be double-counted as independent capital.

## Limitations
In-sample registry winners (selection caveat, Bonferroni p~0.75
from batch 62 stands — a broad matrix does NOT undo selection).
Cells are small (some n in the tens), so per-cell PF/win rate
are noisy; dow's Thursday-short concentration and hammer's
ETH-long tilt (registry notes) can hide inside cells. Dollar
PnL mixes equity-scale effects across the window. Forward
paper remains the arbiter.

Result: PASS — 5/6 cells net-positive (gate >= 4), worst cell
BTC/long -$142.93 = 1.5% of pooled net (gate <= 25%).
See BACKTEST.md.
