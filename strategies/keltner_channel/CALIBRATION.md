# Keltner Channel Breakout — Calibration

No parameter was tuned to PnL. Every parameter below was fixed a
priori from the spec, and the backtest numbers were reported as-is.
A small two-alternate sweep was run after the fact and is reported
honestly below; the shipped config was NOT changed on its basis.

| Parameter | Value | A priori rationale |
|---|---|---|
| Channel | EMA(20) +/- 2.0x ATR(10) | The textbook Keltner setting (Raschke's popularized width); base.keltner defaults to 1.5x, so 2.0x is passed explicitly. |
| Entry | close crosses outside the band | The spec: a band breakout is a volatility-expansion trade. |
| Exit | close back to the centerline | The spec: price back inside the channel ends the breakout thesis. |
| ATR window / stop / trail / target / max hold | 14 / 2.0x / 2.5x / None / 120 bars | Batch-standard risk layer. |
| Risk frac / leverage / fees / slippage | 0.01 / 3.0x / 0.00045 / 0.0001 | Batch-standard risk layer. |
| WARMUP | 30 | EMA(20) needs 20 bars, ATR(10) needs 10; 30 gives margin. |

## Sweep (2 alternates, run after the shipped backtest)

Combined across BTC/ETH/HYPE, same window and risk layer:

| Config | Trades | Win% | Net $ | Profit factor | Fees $ |
|---|---|---|---|---|---|
| **Shipped (EMA20, ATR10, 2.0x)** | **474** | **32.3%** | **-2907.75** | **0.87** | **3504.07** |
| Alt (EMA20, ATR10, 1.5x) | 707 | 32.7% | -3444.86 | 0.89 | 5025.28 |
| Alt (EMA30, ATR10, 2.0x) | 543 | 31.9% | -2853.78 | 0.89 | 3989.22 |

Both alternates also lose by similar amounts — the narrower band
trades more often and pays more in fees, the slower centerline
barely changes the result. The loss is structural (breakouts
mean-revert into the stop), not a parameter accident. Neither was
adopted: picking one on this window would be PnL-tuning a loser.

## Spec decisions / ambiguities

1. **Exit at the centerline, not the band.** The spec says "exit on
   close back inside the channel"; the centerline is the natural
   inside-the-channel line, and it keeps the exit symmetric for
   longs and shorts.
2. **Entries are strict crosses.** A close exactly on a band never
   enters; the cross requires the close strictly above the upper
   band on bar i and at or below it on bar i-1 (and the mirror).
3. **Exits are level-based, entries edge-based.** A trade closes
   the first bar the close is back at or inside the centerline;
   a breakout bar enters exactly once.
4. **No re-entry while outside the band.** The position stays open
   until the centerline exit or the harness stop/trail; a second
   breakout bar while already outside does not add.

## What the exits actually did

Shipped run (474 trades): 406 trades ended on the harness stop /
trail and only 68 on the signal exit (the centerline). The
centerline is a slow exit — by the time price falls back to the
EMA(20) midline, it has usually already hit the 2xATR stop. The
stop-heavy mix is the story of this strategy: entries are roughly
breakeven-to-losing, and the exit timing decides the loss.

No bug fixes requiring re-runs, no PnL-selected tuning.
