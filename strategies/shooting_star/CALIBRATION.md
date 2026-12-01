# Shooting Star / Inverted Hammer — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. "Small body in the lower third" is quantified (required)

The textbooks describe the shape qualitatively. The
shipped implementation reads it as body <= 0.30 x range
with the body midpoint in the lower third of the range.
Without a number there is no strategy to test; the
0.30 / lower-third reading is the brief's value, and
the sensitivity table below shows the choice moves the
trade count a lot (24 -> 68) while never flipping the
sign -- every variant loses.

### 2. Confirmation costs a bar (required)

The brief requires next-bar confirmation before entry.
The signal is stamped on the confirmation bar (i+1)
and executes at bar i+2's open. A pattern-only entry
would enter a bar earlier; the shipped entry is the
confirmed one, and the backtest prices the delay.

### 3. Exit cannot fire on the entry bar

The pattern level is set on the pattern bar. The exit
requires a cross beyond a level already in force on
the prior bar and is blocked on the entry bar, so an
entry and an exit never coincide.

## Diagnostic: shadow-ratio and body-fraction sensitivity

Varying one parameter at a time (combined figures;
shipped values in bold):

| Upper shadow mult | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 1.5 x body | 58 | 24.1% | -$934.80 | 0.69 | $500.10 |
| **2.0 x body (shipped)** | **58** | **24.1%** | **-$934.80** | **0.69** | **$500.10** |
| 3.0 x body | 40 | 17.5% | -$923.35 | 0.57 | $363.82 |

| Body max fraction | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 0.20 x range | 24 | 20.8% | -$89.07 | 0.93 | $236.55 |
| **0.30 x range (shipped)** | **58** | **24.1%** | **-$934.80** | **0.69** | **$500.10** |
| 0.40 x range | 68 | 26.5% | -$1,056.29 | 0.70 | $591.74 |

The shadow multiplier barely matters between 1.5 and
2.0 (identical trade sets -- no confirming pattern has
a shadow ratio in that band on this data) and tightening
it to 3.0 only removes trades without improving the
net. The body fraction is the live dial: loosening it
from 0.2 to 0.3 more than doubles the trades (24 -> 58)
and the loss (-$89 -> -$935); loosening further to 0.4
adds 10 more trades and another -$121. The 0.2 reading
(-$89, PF 0.93) is the least-bad variant and it is
still a loser on 24 trades -- there is no reading here
that turns positive, so nothing justifies re-tuning
the shipped values.

## One-line verdict

- **Shipped (shadow 2.0x, body 0.30):** combined
  -$934.80 on 58 trades, PF 0.69, Sharpe -0.99 --
  a loser, stop-dominated (49 of 58 exits on the
  hard stop). The confirmation bar delays entry past
  the reversal point on 1h crypto.

## Audit

- **Lookahead audit:** no lookahead found. EMA(50)
  and ATR(14) use only bars through i; the pattern
  test uses bar i only; the confirmation test uses
  bars i and i+1 and is stamped on i+1; the exit
  levels are set on the pattern bar and
  forward-filled. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame
  truncated at j.
- **Source check:** the mechanism (small body in the
  lower third, long upper shadow, little/no lower
  shadow, trend context, next-bar confirmation)
  matches the cited sources; the 0.30 body fraction
  and 0.05xATR body floor are the brief's quantified
  adaptations, documented above.
- **Tests:** 20/20 pass (`python3 -m unittest
  strategies.shooting_star.test_shooting_star`).
  Note: `pytest` is not installed in this
  environment, so tests were run via `unittest`;
  the test file is pytest-compatible.
- **No parameter was tuned to PnL.** The EMA (50),
  shadow multiplier (2.0), body fraction (0.30),
  exits, and risk config are fixed from the brief.
