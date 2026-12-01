# Double Top — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. Hard stop is 2xATR, not "above the second top" (required)

The harness stop is ATR-based, not level-based, so the
brief's level stop cannot be implemented as a hard stop.
The pattern invalidation (close above the second top)
is enforced as a signal exit instead. The deviation is
documented in README.md; it does not change the
verdict, since 83 of 108 exits are hard stops and the
signal exit is available in every variant.

### 2. The neckline break must happen after confirmation (required)

The second pivot is only known on bar j+5. A break
that already happened before confirmation does not
fire -- the entry is only recognized on a close below
the neckline on a bar after the pattern arms. This is
the conservative reading of "short on close below the
neckline after the second top confirms".

### 3. Trough measured pivot-bar to pivot-bar (inclusive)

The trough is the lowest low from the first pivot bar
through the second pivot bar, inclusive. The first
pivot bar's own low can be the trough in a shallow
pullback; that is the literal reading of "pullback
trough between them" on a fractal detector.

### 4. Exit cannot fire on the entry bar

The target/top levels are set on the entry bar. The
exit requires a cross beyond a level already in force
on the prior bar and is blocked on the entry bar, so
an entry and an exit never coincide.

## Diagnostic: top-tolerance and trough-depth sensitivity

Varying one parameter at a time (combined figures;
shipped values in bold):

| Top tolerance | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 1% | 65 | 27.7% | -$1,441.41 | 0.65 | $545.49 |
| **2% (shipped)** | **108** | **30.6%** | **-$1,054.24** | **0.83** | **$848.17** |
| 3% | 120 | 28.3% | -$2,209.02 | 0.68 | $892.18 |

| Trough depth | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| 1.0 x ATR | 108 | 30.6% | -$1,054.24 | 0.83 | $848.17 |
| **1.5 x ATR (shipped)** | **108** | **30.6%** | **-$1,054.24** | **0.83** | **$848.17** |
| 2.0 x ATR | 108 | 30.6% | -$1,054.24 | 0.83 | $848.17 |

The trough-depth test never binds on this data: every
pattern that passes the tolerance and rejection tests
already has a trough deeper than 2.0xATR, so all three
depth readings are the identical 108-trade set. The
top tolerance is the live dial: tightening to 1% cuts
the trades to 65 and worsens the net (-$1,441);
loosening to 3% adds 12 trades and more than doubles
the loss (-$2,209). The shipped 2% is the least-bad
reading and it still loses by -$1,054, so nothing
here justifies re-tuning the shipped values.

## One-line verdict

- **Shipped (tol 2%, depth 1.5xATR):** combined
  -$1,054.24 on 108 trades, PF 0.83, Sharpe -0.76 --
  a loser on the largest pattern sample in this batch,
  stop-dominated (83 of 108 exits on the hard stop).
  The neckline break on 1h crypto is more often a
  sweep that reclaims than a measured move.

## Audit

- **Lookahead audit:** no lookahead found. The pivot
  detector is computed with future bars in the
  intermediate series, but the loop only reads pivot
  j at bars i >= j+5, once all 5 following bars are
  known; the trough, rejection, ATR, and neckline
  tests all use bars through i. Two truncation tests
  (`test_no_lookahead_truncation` on flat data and
  `test_no_lookahead_truncation_on_pattern` on the
  canonical pattern) confirm signal values at bar j
  are identical whether computed on the full frame
  or on the frame truncated at j.
- **Source check:** the mechanism (two swing highs
  within 2%, >= 10 bars apart, >= 1.5xATR trough,
  rejection at the second top, short on a close
  below the neckline, target = pattern height
  projected down) matches the cited sources; the
  10-bar fractal detector and the 0.25xATR rejection
  shadow floor are the brief's deterministic
  implementations, documented above.
- **Tests:** 17/17 pass (`python3 -m unittest
  strategies.double_top.test_double_top`). Note:
  `pytest` is not installed in this environment, so
  tests were run via `unittest`; the test file is
  pytest-compatible.
- **No parameter was tuned to PnL.** The fractal
  half-width (5), top tolerance (2%), separation
  (10), trough depth (1.5xATR), exits, and risk
  config are fixed from the brief.
