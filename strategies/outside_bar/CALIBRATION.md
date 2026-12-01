# Outside Bar — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. The size test excludes the outside bar itself (required)

The brief says the outside bar's range must be >= 1.3x
the 20-bar median range. The shipped implementation
measures the median over the 20 bars before the outside
bar (column `med_range20`, shifted by one). Including
the outside bar -- a large bar by construction -- in its
own median would inflate the threshold and is not what
"the 20-bar median range" means for a bar being tested
against its own history.

### 2. Entries fire on the cross, not on the level

The brief says "long on close above the outside bar's
high". The shipped implementation fires on the first bar
whose close crosses above the mother high (and stays out
while price remains above it), rather than on every bar
whose close merely sits above the level. Without the
cross, a single mother bar would re-enter on every bar
after each exit while price stayed above its high. The
cross is the standard reading of a breakout entry.

### 3. No freshness window on the mother bar

The brief sets no expiry on a mother bar, so the shipped
implementation carries the most recent mother bar's
levels forward until a newer outside bar replaces them.
In practice the levels refresh constantly (323-339
qualifying outside bars per coin, ~5% of bars), so
staleness is bounded by the next outside bar rather than
by any explicit window.

## Diagnostic: parameter sensitivity

Varying one parameter at a time (combined figures;
shipped in bold):

| Variant | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| **Shipped (range 1.3, EMA50, stop 2.0, trail 3.0)** | **726** | **34.2%** | **-$3,904.98** | **0.89** | **$5,478.07** |
| Range 1.0x median | 847 | 32.6% | -$6,145.25 | 0.85 | $6,053.90 |
| Range 1.5x median | 632 | 35.1% | -$1,324.53 | 0.96 | $4,789.18 |
| Range 2.0x median | 472 | 36.9% | +$443.57 | 1.02 | $3,693.09 |
| EMA 20 | 818 | 33.5% | -$4,799.49 | 0.88 | $5,858.51 |
| EMA 100 | 639 | 35.5% | -$1,598.95 | 0.95 | $4,897.84 |
| Stop 1.5xATR | 786 | 31.0% | -$6,274.67 | 0.86 | $7,450.18 |
| Stop 3.0xATR | 708 | 35.5% | -$2,699.40 | 0.89 | $3,674.68 |
| No trail | 637 | 29.0% | -$6,256.62 | 0.83 | $4,695.50 |

The response is monotone in the range filter: stricter
mother bars (fewer, larger expansions) lose less, and at
2.0x median the combined figure turns marginally positive
(+$443.57 on 472 trades, PF 1.02). That is breakeven, not
an edge: PF 1.02 over 472 trades with a 36.9% win rate is
within noise of zero, and it is the best of nine variants
looked at after the fact. The EMA filter does not rescue
anything either way (EMA 20 is worse than EMA 50, EMA
100 is better but still -$1,599), and the stop is doing
heavy lifting in the wrong direction: tightening it to
1.5xATR nearly doubles the loss and the fees, while
widening it to 3.0xATR still loses -$2,699. Removing the
trail is the worst variant (-$6,257), so the 3xATR trail
is earning its keep -- it is the only exit that banks
anything before the stop does.

The honest summary of the grid: the setup loses at every
reasonable setting, and the one breakeven reading (range
2.0x) is a post-hoc extreme of the filter, not a
discovery. Do not ship a different range multiplier on
the strength of this diagnostic.

## One-line verdict

- **Shipped (range 1.3x median):** combined -$3,904.98
  on 726 trades, PF 0.89, Sharpe -0.84 -- a clear loser,
  78% stop-outs, $5,478 of fees on $1,573 of gross profit.
  The mother-bar breakout has no edge at 1.3x on this
  data; the 2.0x reading (+$444, PF 1.02) is breakeven
  noise and must not be chased.

## Audit

- **Lookahead audit:** no lookahead found. ATR(14) and
  EMA(50) use only bars through i; the median range uses
  bars i-20..i-1 (shifted); the outside-bar test compares
  bars i-1 and i only; the mother-bar levels are set on
  the outside bar and forward-filled. The truncation
  tests (`test_no_lookahead_truncation`,
  `test_no_lookahead_truncation_with_mother_bar`)
  confirm indicator and signal values at bar j are
  identical whether computed on the full frame or on the
  frame truncated at j.
- **Source check:** the mechanism (outside bar engulfs
  the prior bar, range >= 1.3x the 20-bar median, long on
  a close above the mother high / short below the mother
  low, EMA(50) trend filter, exit on a close back through
  the opposite side) matches the cited Brooks / Williams
  description; the shifted median and the cross-based
  entry are the documented adaptations above.
- **Tests:** 21/21 pass (`python3 -m pytest
  strategies/outside_bar/test_outside_bar.py -q`).
- **No parameter was tuned to PnL.** The range
  multiplier (1.3), median window (20), EMA (50), exits,
  and risk config are fixed from the brief.
