# True Strength Index — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Double-EMA periods | 25, then 13 | The spec (Blau's canonical TSI): a 25-period first smoothing and a 13-period second smoothing. |
| Signal EMA | 7 | The spec: the canonical TSI signal line. |
| Zero-line filter | entries only on the agreeing side | The spec: a cross only counts when TSI is on the same side of zero as the trade direction. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 100 | Double EMA(25,13) + signal EMA(7) + margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|
| **Shipped (signal 7)** | **611** | **-4,382.92** | **0.80** | **4,333.80** |
| Alt A faster (signal 5) | 695 | -3,731.81 | 0.84 | 4,911.10 |
| Alt B slower (signal 14) | 428 | -1,376.18 | 0.92 | 3,232.92 |

Slowing the signal line helps a lot (−$1,376 vs −$4,383,
PF 0.92 vs 0.80) by cutting 183 whipsaw trades and $1,101
in fees, but it stays negative: the cross is still a lagging
entry that pays chop on both sides. Faster is worse (more
trades, more fees, still negative). The direction of the
sweep is informative — slower is better — but no alternate
turns the strategy positive, so neither was adopted.

## Spec decisions / ambiguities

1. **EMAs are standard span EMAs** (alpha = 2 / (span + 1),
   adjust=False) from `strategies.base`, per the spec's
   "EMA(EMA(m,25),13)". Blau's original formulation uses the
   same exponential smoothing; the span convention is the
   standard one.
2. **Zero denominator → TSI 0.** On a perfectly flat stretch
   the double-smoothed |m| is exactly 0; the guard returns
   TSI = 0 (unit-tested) instead of NaN/inf. NaN before the
   double smoothing warms up stays NaN.
3. **Crosses use the base helpers** `crossed_above` /
   `crossed_below` (strict inequality on bar i, non-strict
   on bar i−1), so a cross needs two consecutive valid rows;
   the first possible entry bar is 44 (TSI valid at 37,
   signal at 43).
4. **Exit on either cross.** The long exit fires on a cross
   below the signal OR a cross below zero, whichever comes
   first; the zero-line exit is what cuts a long when
   momentum rolls over without a signal cross.

## What the exits actually did

Shipped run (611 trades): 326 signal exits vs 285 stop exits.
The signal exit is doing real work here — roughly half the
trades close on the cross/zero-line exit before the stop.
The loss is an entry problem (28.0% win rate), not an exit
problem.

No bug fixes requiring re-runs, no PnL-selected tuning.
