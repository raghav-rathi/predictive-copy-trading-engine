# Slow Stochastic Crossover — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| %K lookback | 14 | Lane's canonical stochastic period; the StockCharts default. |
| Smoothing | SMA(3) twice (slow %K, then %D) | The textbook "slow stochastic" construction: %K smoothed once, %D is the SMA(3) of that. |
| Oversold / overbought | 20 / 80 | Lane's standard extreme levels for the stochastic (80/20, not RSI's 70/30). |
| Entry | cross + extreme level on the same bar | The spec: the cross must happen while %K is still in extreme territory. |
| Exit | opposite cross | The spec: the cross back across %D ends the trade. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | %K needs 14 bars, %D needs 14+3+3 = 20; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (14, 3, 3)** | **1058** | **30.3%** | **-10988.19** | **0.63** | **6640.72** |
| Alt A (14, 5, 3) slower smoothing | 635 | 30.6% | -4976.69 | 0.80 | 4292.52 |
| Alt B (21, 3, 3) longer lookback | 1154 | 30.6% | -11443.04 | 0.64 | 6995.38 |

Slower smoothing (SMA(5) instead of SMA(3)) cuts the trade
count by 40% and more than halves the loss — fewer whipsaw
crosses, fewer fee round trips — but it still loses -$4,977
with a profit factor of 0.80. A longer %K lookback (21) changes
almost nothing. The (14, 5, 3) variant was NOT adopted: picking
it on this window would be PnL-tuning a still-losing
configuration.

## Spec decisions / ambiguities

1. **Entry is edge-based, not level-based.** A cross is required:
   %K merely sitting below 20 (or above 80) without crossing %D
   does not enter. A level-only entry would fire on nearly every
   bar of an extended oversold stretch.
2. **The extreme-level test uses the cross bar's %K.** The cross
   must occur while slow %K is still < 20 (long) / > 80 (short)
   on that same bar.
3. **Exits are the opposite cross, with no level condition.** A
   long exits on any %K cross below %D, wherever %K sits.
4. **Flat-range bars (HH == LL) make %K NaN**, and no signal
   fires on those bars; the NaN propagates through both SMAs.
5. **%D is the SMA(3) of slow %K**, i.e. the double-smoothed
   construction, not the SMA(3) of fast %K.

## What the exits actually did

Shipped run (1,058 trades): 782 trades ended on the signal exit
(the opposite cross) and 276 on the harness stop/trail. The
signal-exit-heavy mix is the story of this strategy: %K
oscillates around %D, so positions churn in and out and fees
eat the book.

No bug fixes requiring re-runs, no PnL-selected tuning.
