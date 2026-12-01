# Volume Spike — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. The fade needs a confirming bar (required)

The brief requires the next bar to confirm in the fade
direction, so the signal fires on the confirmation bar
(i+1), not on the climax bar itself. Entering on the
climax bar's close would trade before the confirmation
exists.

### 2. The volume average includes the climax bar

vol_ma20 is the trailing 20-bar mean including bar i.
A climax bar therefore partly raises its own threshold
(a 300-volume bar on a 100 average reads as 2.5x a
110 average, not 2.5x a 100 average). Using the 20
bars strictly before i would lower the bar slightly;
the shipped reading is the standard trailing-average
one and is the stricter of the two.

### 3. Exit cannot fire on the entry bar

The invalidation level is set on the entry-signal bar.
`long_exit` / `short_exit` require a level already in
force on the prior bar, and are blocked on any bar
where the level was just (re)set, so an entry and an
exit never coincide. Without this guard a confirmation
bar closing a hair beyond the climax extreme could
exit the trade on the bar it entered.

## Diagnostic: threshold sensitivity

Varying ONE threshold at a time (combined figures;
shipped 2.5x volume / 1.5x range in bold):

| Volume mult | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 2.0x | 168 | 38.1% | -$394.46 | 0.95 | $1,294.58 |
| **2.5x (shipped)** | **109** | **39.4%** | **-$195.21** | **0.97** | **$867.49** |
| 3.0x | 78 | 42.3% | +$732.35 | 1.19 | $630.46 |

| Range mult | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 1.25x | 114 | 39.5% | -$264.65 | 0.96 | $907.75 |
| **1.5x (shipped)** | **109** | **39.4%** | **-$195.21** | **0.97** | **$867.49** |
| 2.0x | 76 | 46.1% | +$1,127.59 | 1.30 | $626.74 |

Both stricter readings print positive (+$732 at vol
3.0x, +$1,128 at range 2.0x) on fewer trades -- but
that is exactly what a threshold sweep on a
breakeven strategy looks like: tightening the filter
cuts the worst fades and the fee bill together, and
the "improvement" is 78 and 76 trades respectively,
with no out-of-sample check. The shipped 2.5x / 1.5x
is the brief's value; do not ship 3.0x or 2.0x on the
strength of this diagnostic. The honest conclusion
from the sweep is that the fade is marginal at every
threshold, not that a stricter threshold found an edge.

## One-line verdict

- **Shipped (vol 2.5x / range 1.5x):** combined
  -$195.21 on 109 trades, PF 0.97, Sharpe -0.11 --
  breakeven before fees, a loser after them, with 90
  of 109 exits decided by the hard stop rather than
  the pattern. Not an edge.

## Audit

- **Lookahead audit:** no lookahead found. vol_ma20
  and range_med20 use only bars through i; the climax
  test, the close-location test and the confirmation
  test use bars i and i+1 only, and the signal fires
  on bar i+1. The truncation test
  (`test_no_lookahead_truncation`) confirms indicator
  and signal values at bar j are identical whether
  computed on the full frame or on the frame truncated
  at j.
- **Source check:** the mechanism (extreme volume +
  wide range = climax; close location = exhaustion
  direction; next-bar confirmation before fading)
  matches the cited Bulkowski / Williams material; the
  2.5x / 1.5x thresholds and the midpoint-confirmation
  rule are the brief's values, documented above.
- **Tests:** 19/19 pass (`python3 -m pytest
  strategies/volume_spike/test_volume_spike.py -q`).
- **No parameter was tuned to PnL.** The volume
  multiplier (2.5), range multiplier (1.5), windows
  (20/20), exits, and risk config are fixed from the
  brief.
