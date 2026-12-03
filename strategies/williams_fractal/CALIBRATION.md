# Williams Fractal Breakout — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Fractal half-width | 2 (5-bar pattern) | The canonical Bill Williams fractal: two bars on each side of the center. |
| Confirmation | level recorded at center + 2 | The pattern is only known once the two right-hand bars close; recording it earlier would be lookahead. |
| Entry | close crosses the last confirmed fractal level | The spec: trade the break of the most recent fractal. |
| Exit | close crosses the opposite fractal level | The spec: exit on the opposite fractal break. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 20 | First fractal can confirm at bar 4; 20 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (5-bar)** | **1143** | **33.1%** | **-4941.94** | **0.90** | **7883.66** |
| Alt half=3 (7-bar) | 922 | 34.3% | +131.88 | 1.00 | 7128.69 |
| Alt half=1 (3-bar) | 1554 | 31.9% | -12392.71 | 0.77 | 9026.76 |

The 7-bar variant is a scratch (+$132, PF exactly 1.00) and
the 3-bar variant is much worse (-$12,393) — wider fractals
filter out more false breaks but trade less, narrower ones
chase every wiggle. Neither was adopted: the 7-bar scratch
is a coin flip, and picking it on this window would be
PnL-tuning a losing configuration.

## Spec decisions / ambiguities

1. **Confirmation bar, not center bar.** The fractal level
   appears at center + 2. A system that traded the center
   bar's high as soon as it printed would be peeking at two
   future bars.
2. **Strict inequality.** A fractal needs the center high
   strictly above all four neighbours (strictly below for
   lows). Flat stretches print no fractal.
3. **Last level is forward-filled.** The entry level is the
   most recent *confirmed* fractal; older levels are forgotten
   as soon as a new one confirms.
4. **Level jumps cannot manufacture a cross.** Entries use
   `crossed_above`/`crossed_below` on (close, level): if a new
   fractal confirms above the close, the close must still
   actually move through it.
5. **Exits are the opposite break, not a stop-only exit.**
   A long exits when the close breaks the last down-fractal
   low; the harness stop/trail/max-hold can still close it
   first, and usually does (927 of 1,143 trades).

## What the exits actually did

Shipped run (1,143 trades): 927 trades ended on the harness
stop / trail and only 216 on the signal exit (the opposite
fractal break). The opposite break is a slow exit — a new
fractal takes at least 5 bars to form and confirm, by which
time price has usually already hit the 2xATR stop. The
stop-heavy mix is the story of this strategy: entries break
out, then reverse into the stop before the exit thesis can
even form.

No bug fixes requiring re-runs, no PnL-selected tuning.
