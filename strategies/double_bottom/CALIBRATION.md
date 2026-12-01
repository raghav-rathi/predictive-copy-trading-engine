# Double Bottom — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 4xATR stop, 3xATR
trail, 240-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. Swing lows are trailing new-lows, not centered fractals (required)

The textbook fractal low needs the 5 bars after the low
to confirm it, which is lookahead if the pattern is
allowed to complete on the second bottom's bar. The
shipped implementation defines a swing low as a new
10-bar low, knowable at the close of the bar itself.
This also makes the >= 10-bar separation nearly
automatic for near-equal lows: a second low within 2%
of the first cannot be a new 10-bar low while the first
low is still inside its trailing window.

### 2. The pattern stop and target are close-based signal exits

The harness stop/target are fixed ATR multiples, but the
pattern stop (second-bottom low) and target (neckline +
height) vary per pattern (median height ~3.9x ATR, range
1.5x-17x ATR on this window). They are implemented as
`long_exit` signals instead. The 4xATR harness stop is
sized to the median pattern height so it acts as a
backstop just beyond the typical pattern stop, not as the
primary exit.

### 3. The bottom-break exit leg is effectively dead

All 28 signal exits in the shipped run are target hits;
the close-below-bottom leg fired zero times. Two reasons:
the 4xATR stop sits at about the same distance as the
pattern bottom and triggers intrabar first, and a swing
low more than 2% below the bottom invalidates the pattern
and clears the level before a close below it can be
tested. The effective stop is therefore the 4xATR harness
stop, not the textbook second-bottom stop. This is a
property of the implementation, not a bug: the pattern
stop would only bind for bottoms much closer than the
median height.

## Diagnostic: parameter sensitivity

Varying one parameter at a time (combined figures;
shipped in bold):

| Variant | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| **Shipped (tol 0.02, peak 1.5, fresh 40, stop 4.0)** | **84** | **41.7%** | **-$308.78** | **0.88** | **$439.01** |
| Low tolerance 0.01 | 61 | 44.3% | +$9.94 | 1.01 | $338.26 |
| Low tolerance 0.03 | 100 | 38.0% | -$547.59 | 0.83 | $494.75 |
| Peak 1.0xATR | 84 | 41.7% | -$308.78 | 0.88 | $439.01 |
| Peak 2.0xATR | 81 | 40.7% | -$263.87 | 0.89 | $429.77 |
| Freshness 20 bars | 67 | 41.8% | -$158.43 | 0.92 | $349.88 |
| Freshness 80 bars | 104 | 41.3% | -$440.12 | 0.86 | $517.88 |
| Stop 2.0xATR | 93 | 37.6% | -$851.82 | 0.84 | $935.69 |
| Stop 6.0xATR | 84 | 41.7% | -$204.60 | 0.88 | $292.89 |
| Swing window 5 bars | 106 | 38.7% | -$296.77 | 0.91 | $571.53 |

Nothing rescues the strategy. The best variant (tolerance
0.01) is +$9.94 on 61 trades -- zero, not an edge -- and
every other variant loses between -$158 and -$852. The
peak test barely binds at all: loosening it to 1.0xATR
changes nothing (once two lows are within 2%, the rebound
peak is essentially always >= 1.5xATR), and tightening it
to 2.0xATR costs only 3 trades. The stop is the most
consequential choice (2.0xATR nearly triples the loss and
more than doubles fees), which says the trades being taken
need room -- but giving them more room (6.0xATR) still
loses. The pattern does not pay on this data at any
setting in the grid; the shipped config is the brief's
values, not a tuned optimum.

## One-line verdict

- **Shipped:** combined -$308.78 on 84 trades, PF 0.88,
  Sharpe -0.50 -- a small, clean loser, and no parameter
  variant in the grid turns it positive by more than
  noise. Do not ship a different parameter set on the
  strength of this diagnostic.

## Audit

- **Lookahead audit:** no lookahead found. ATR(14) uses
  only bars through i; swing-low events are trailing
  new-lows known at the close; the rebound peak uses
  highs strictly between the two bottoms; the entry uses
  the close of bar i against a neckline set at or before
  bar i. The truncation tests (`test_no_lookahead_truncation`,
  `test_no_lookahead_truncation_with_pattern`) confirm
  indicator and signal values at bar j are identical
  whether computed on the full frame or on the frame
  truncated at j.
- **Source check:** the mechanism (two lows within 2%,
  rebound peak as neckline, long on the neckline break,
  stop below the second bottom, target = pattern height
  projected up) matches the cited Bulkowski / Investopedia
  description; the trailing new-low swing definition and
  the close-based pattern exits are the documented crypto
  adaptations above.
- **Tests:** 19/19 pass (`python3 -m pytest
  strategies/double_bottom/test_double_bottom.py -q`).
- **No parameter was tuned to PnL.** The swing window
  (10), low tolerance (0.02), peak multiplier (1.5),
  freshness (40), exits, and risk config are fixed from
  the brief.
