# Engulfing — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-52 window
2026-03-14 22:00 UTC → 2026-12-01 14:00 UTC, 6,280 bars
BTC/ETH, 6,278 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 120-bar max hold). The shipped config was fixed
from the brief before any backtest was run; the variants
below are diagnostic only.

## Spec corrections / adaptations

### 1. Volume benchmark excludes the engulfing bar (required for a literal reading)

The brief says "engulfing bar volume > 1.2x 20-bar
average" without specifying which 20 bars. The shipped
implementation benchmarks against the SMA(20) of volume
through the PRIOR bar, so the engulfing bar's own
volume never inflates its own benchmark. Including the
engulfing bar in its own average would let a large
volume bar raise the bar it has to clear -- a
self-referential test. The choice is documented for
reproducibility; it changes the trade count by a few
percent, not the verdict.

### 2. Exits drop the trend filter (required for the exit to exist)

An entry is taken in a downtrend (close below EMA(50)),
so by construction the close is below EMA(50) at entry.
A bearish engulfing that reverses the trade will usually
print before the close has climbed back above EMA(50).
Requiring the trend filter on the exit would make the
exit nearly unreachable and leave the trade to the stop
/ trail alone. The shipped exit is the opposite
engulfing shape plus the same volume filter, no trend
filter. With the filter dropped, 96 of 333 exits are
signal exits; with it on, the signal-exit count would
collapse toward zero and the stop share would rise
further. This is a structural property of the
entry/exit pair, not a tuning choice.

### 3. Body comparison is strict

The engulfing body must be strictly larger than the
engulfed body. An exact-size engulf (open == prior
close, close == prior open) does not fire. This is the
textbook reading ("the second body is larger than the
first"); equality is measure-zero on 1h crypto anyway.

## Diagnostic: volume-filter sensitivity

Varying the ONE key parameter, the volume multiplier
(combined figures; shipped 1.2x in bold):

| Volume multiplier | Trades | Win% | Net $ | PF | Fees |
|---|---|---|---|---|---|
| off (0.0x) | 1,060 | — | -$12,291.31 | 0.63 | $6,701.81 |
| **1.2x (shipped)** | **333** | **33.9%** | **-$3,802.34** | **0.78** | **$2,531.57** |
| 1.5x | 226 | — | -$3,910.04 | 0.68 | $1,766.13 |

The filter is the whole strategy's only defence: turning
it off more than triples the trade count (333 -> 1,060)
and more than triples the loss (-$3,802 -> -$12,291) --
the unfiltered pattern is pure churn. Tightening it to
1.5x cuts the trades to 226 but does not help the net
(-$3,910, PF 0.68): the extra volume requirement filters
out good and bad entries alike. The response is
non-monotonic and every variant loses, so nothing here
justifies re-tuning the shipped 1.2x: it is the brief's
value, and the 1.5x reading is no better. Do not ship a
different multiplier on the strength of this diagnostic.

## One-line verdict

- **Shipped (volume 1.2x):** combined -$3,802.34 on
  333 trades, PF 0.78, Sharpe -1.53 -- a loser on a
  large sample, stop-dominated (237/333 exits are
  stops). The volume filter cuts the loss by two
  thirds versus unfiltered, but the pattern still
  loses on all three coins. Reject.

## Audit

- **Lookahead audit:** no lookahead found. EMA(50)
  and ATR(14) use only bars through i; the pattern
  compares bars i-1 and i only; the volume average is
  shifted by one bar so it uses only bars through i-1.
  The truncation test (`test_no_lookahead_truncation`)
  confirms indicator and signal values at bar j are
  identical whether computed on the full frame or on
  the frame truncated at j.
- **Source check:** the mechanism (full body engulf,
  larger second body, trend filter, volume
  confirmation) matches Bulkowski and the StockCharts
  dictionary; the prior-bar volume benchmark and the
  trend-free exit are documented adaptations above.
- **Tests:** 16/16 pass (`python3 -m unittest
  strategies.engulfing.test_engulfing`; pytest is not
  installed in this environment, so the unittest
  runner was used on the same test module).
- **No parameter was tuned to PnL.** The EMA (50),
  volume average (20), volume multiplier (1.2), exits,
  and risk config are fixed from the brief.
