# CCI +/-100 Breakout (Thrust) — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| CCI | (20, 0.015, ±100) | Lambert's standard: 20-bar window, 0.015 scaling constant, ±100 levels (the StockCharts CCI construction). |
| Mean deviation | mean of \|TP - SMA(TP)\| over the window | The canonical TA-Lib CCI definition: the current window's mean applied to every bar in the window. |
| Entry | CCI crosses above +100 (long) / below -100 (short) | The spec: the breakout/thrust reading — the push THROUGH the level is the trade. |
| Exit | CCI crosses back below +100 (long) / above -100 (short) | The spec: falling back inside the level means the thrust has faded. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 40 | CCI needs 20 bars; 40 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (20, ±100)** | **1776** | **27.6%** | **-12396.28** | **0.71** | **10834.41** |
| Alt (14, ±100) | 2201 | 27.9% | -14975.03 | 0.66 | 12429.54 |
| Alt (20, ±150) | 1124 | 30.7% | -7855.63 | 0.72 | 8144.14 |

A faster CCI(14) fires more often and loses more; a wider
±150 level fires less often, lifts the win rate to 30.7%, and
loses less (-$7,856) — but still loses with PF 0.72. The edge
is not in the CCI parameters: every variant is a loser. The
(20, ±150) variant was NOT adopted: picking it on this window
would be PnL-tuning a still-losing configuration.

## Spec decisions / ambiguities

1. **Breakout vs reversion.** The entry is the push THROUGH the
   level (cross above +100 / below -100), not the return through
   it. That is what distinguishes this system from cci_extreme.
2. **Entry is edge-based, not level-based.** A CCI that stays
   above +100 for many bars enters only on the bar it first
   crosses the level; later bars while CCI stays beyond the
   level do not re-enter.
3. **Exit is the loss of the level, not the zero line.** A long
   exits when CCI crosses back below +100, even if CCI is still
   strongly positive — the thrust, not the trend, is the thesis.
4. **Mean deviation uses the window's own SMA.** Each bar's
   deviation is |TP - SMA(TP)| where the SMA is that bar's
   trailing 20-bar mean (the TA-Lib definition), not a
   deviation from a fixed reference.
5. **Zero mean deviation maps to CCI = 0** (flat window), not
   NaN; CCI itself stays NaN until 20 bars, and no signal fires
   on those bars.

## What the exits actually did

Shipped run (1,776 trades): 1,321 trades ended on the signal
exit (CCI falling back inside the level) and 455 on the harness
stop / trail. The exits fire as designed — the problem is the
entries: thrusts rarely follow through, so the signal exit
usually closes a small loser rather than a winner.

No bug fixes requiring re-runs, no PnL-selected tuning.
