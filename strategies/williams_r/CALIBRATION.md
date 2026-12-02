# Williams %R — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| %R lookback | 14 | Williams' canonical period; the standard %R default. |
| Oversold / overbought | -80 / -20 | Williams' standard extreme levels. |
| Entry | cross of the extreme level | The spec: the turn OUT of oversold/overbought, not merely sitting in it. |
| Exit | reaching the opposite extreme (level) | The spec: a long exits when %R reaches -20, a short when it reaches -80. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | %R needs 14 bars; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped %R(14)** | **1661** | **45.7%** | **-16851.96** | **0.68** | **8386.99** |
| Alt A %R(10) faster | 1940 | 50.3% | -16609.82 | 0.71 | 10145.79 |
| Alt B %R(21) slower | 1380 | 43.4% | -12867.05 | 0.75 | 7895.54 |

A faster %R(10) lifts the win rate above 50% but still loses
-$16,610 on 1,940 trades (more churn, $10,146 in fees). A
slower %R(21) loses least (-$12,867, PF 0.75) by trading less,
but it is still a clear loser. Neither alternate was adopted:
picking one on this window would be PnL-tuning a still-losing
configuration.

## Spec decisions / ambiguities

1. **Entries are edge-based, exits are level-based.** A long
   enters only on the bar %R crosses above -80; merely sitting
   above -80 does not enter. A long exits on ANY bar with
   %R >= -20, no cross required — including the bar %R first
   crosses -20 upward.
2. **The exit levels are inclusive.** %R == -20 exactly exits a
   long; %R == -80 exactly exits a short.
3. **No exit condition on the entry side.** A long entry bar can
   never also be a long exit (it would need %R >= -20 on the
   same bar it crosses -80, impossible since -80 < -20), and
   likewise for shorts.
4. **Flat-range bars (HH == LL) make %R NaN**, and no signal
   fires on those bars.
5. **%R = fast %K - 100** by construction (same HH/LL window);
   the oscillator is the un-smoothed stochastic, which is why
   it whipsaws more than the slow stochastic.

## What the exits actually did

Shipped run (1,661 trades): 893 trades ended on the harness
stop / trail and 768 on the signal exit (reaching the opposite
extreme). The stop-heavy exit mix is the story of this
strategy: %R takes too long to travel from -80 to -20, so the
2xATR stop cuts the trade first.

No bug fixes requiring re-runs, no PnL-selected tuning.
