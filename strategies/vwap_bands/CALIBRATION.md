# Rolling VWAP Bands — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| VWAP window | 24 bars (24h on 1h bars) | One full day of volume-weighted fair value — the natural session length for a rolling VWAP. |
| Band width | ±1.5 std of (close − VWAP), same 24 bars | 1.5σ is far enough out that a cross is a real stretch, not noise; the width adapts to volatility. |
| Entry | close crosses outside the band | The spec: a breakout read — a close outside the band bets on momentum, not reversion. |
| Exit | close back to the VWAP line | The spec: hold until price returns to fair value; the harness stop does the cutting meanwhile. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 60 | Bands valid from bar 46; 60 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped window 24, k=1.5** | **843** | **35.3%** | **-1270.21** | **0.97** | **6521.54** |
| Alt window 12, k=1.0 | 1810 | 29.7% | -11657.59 | 0.79 | 10863.03 |
| Alt window 48, k=2.0 | 421 | 34.7% | -955.62 | 0.95 | 3156.80 |

The tight alternate is far worse (-$11,658, PF 0.79): a
12-bar window with 1.0σ bands fires 1,810 times — nearly
every wiggle outside a narrow band is traded, and the fees
alone ($10,863) exceed the shipped strategy's entire loss.
The wide alternate is a near-tie with shipped (-$956 vs
-$1,270, PF 0.95 vs 0.97) on half the trades and half the
fees — a wider, slower band loses less by trading less, not
by finding better entries. Neither was adopted: picking the
wide band on this window would be PnL-tuning a no-edge
configuration.

## Spec decisions / ambiguities

1. **Breakout read, not reversion.** The classic VWAP-band
   trade fades the band; this spec trades the break of the
   band for momentum. The choice is documented in signals.py
   and is the whole thesis — a fade would be a different
   strategy.
2. **Deviation std is of (close − VWAP), not of close.** The
   band width is the dispersion of price around its own
   volume-weighted mean, so the bands hug VWAP in quiet
   tapes and widen when price actually stretches.
3. **Bands use the same 24-bar window as VWAP.** No separate
   lookback for the deviation; one window governs both.
4. **Cross is strict.** An entry requires the close strictly
   outside the band on bar i and at or inside it on bar i-1
   (and the mirror below). A close exactly on the band never
   enters.
5. **VWAP uses typical price.** (high + low + close) / 3,
   volume-weighted — the standard VWAP definition, not a
   close-weighted shortcut.
6. **The first band break can be masked.** If price is already
   outside the band when it first becomes valid (bar 46), no
   cross fires — the break "happened" during the NaN warmup.
   Warmup 60 bars means the harness ignores this region anyway.

## What the exits actually did

Shipped run (843 trades): 651 trades ended on the harness stop
/ trail and only 192 on the signal exit (the return to VWAP).
The VWAP exit is a wide exit — price has to come all the way
back to fair value — so by the time it would fire, the 2xATR
stop has usually already closed the trade. The stop-heavy mix
is the story of this strategy: entries are roughly breakeven,
and the exit timing decides the small loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
