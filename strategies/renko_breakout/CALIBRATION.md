# Renko Brick-Range Breakout — Calibration

Diagnostic checks on the same Hyperliquid 1h data as
BACKTEST.md (BTC/ETH/HYPE, pinned batch-51 window
2026-03-14 22:00 UTC → 2026-11-30 14:00 UTC, 6,256 bars
BTC/ETH, 6,254 HYPE; same costs/sizing, 2xATR stop, 3xATR
trail, 200-bar max hold). The shipped config was fixed from
the brief before any backtest was run; the variant below
is diagnostic only.

## Sensitivity: level window 20 -> 10 bricks

Varying ONE parameter -- the Donchian window, 20 bricks
shipped vs 10 bricks -- keeping everything else identical:

| Variant | Coin | Trades | Win% | Net $ | Sharpe | PF |
|---|---|---|---|---|---|---|
| 20 bricks (shipped) | BTC | 73 | 31.5% | +$169 | 0.23 | 1.04 |
| 20 bricks (shipped) | ETH | 72 | 31.9% | -$156 | -0.05 | 0.96 |
| 20 bricks (shipped) | HYPE | 72 | 33.3% | +$207 | 0.25 | 1.05 |
| 20 bricks (shipped) | **Combined** | **217** | **32.3%** | **+$220** | **0.14** | **1.02** |
| 10 bricks | BTC | 93 | 32.3% | +$319 | — | 1.06 |
| 10 bricks | ETH | 92 | 33.7% | +$122 | — | 1.03 |
| 10 bricks | HYPE | 104 | 33.7% | +$374 | — | 1.06 |
| 10 bricks | **Combined** | **289** | **33.3%** | **+$815** | — | **~1.05** |

The 10-brick window adds +$595 combined (more, slightly
earlier breakouts: 289 trades vs 217) and turns ETH green,
but both variants are within a few hundred dollars of
breakeven on ~$30k -- the difference is noise on 217-289
trades, not an edge. Do not ship the 10-brick window on
the strength of this: picking it would be tuning to PnL
on this window. The honest read is that the brick
breakout as specified is a ~breakeven system either way.

## What the backtest shows about the exits

All 217 shipped trades exit on the 2xATR stop; the signal
exits (cross back through the opposite brick extreme) fire
zero times, and max_hold never fires either. That is a
property of the geometry, not a bug: after a breakout
above the 20-brick top, the opposite extreme (the lowest
of the last 20 down-brick bottoms) is a full range away,
while the 2xATR stop sits a couple of ATRs from entry --
the stop is nearly always reached first. The signal exit
is therefore a dead letter in this window; the trade is
effectively "breakout entry, 2xATR stop, 3xATR trail".
Any future version that wants the signal exit to matter
would need a much closer exit level (e.g. the last
completed brick edge), not a parameter tweak here.

## No-gap adaptation (24/7 crypto)

Classic Renko assumes session gaps and brick formation on
closes; crypto trades 24/7 with no gaps, so bricks are
built bar-by-bar from hourly closes with no session logic
at all. A brick can complete mid-trend on any bar, and
several can complete on one bar when the close jumps.
Nothing else in the textbook rule needed adapting.

## Audit

- **Lookahead audit:** no lookahead found. Brick state at
  bar i uses only closes through i; ATR(14) is Wilder
  smoothing; signals compare each bar's close only to the
  prior bar's levels (shift(1)). The truncation test
  (`test_no_lookahead_truncation`) confirms indicator and
  signal values at bar j are identical whether computed on
  the full frame or on the frame truncated at j.
- **Source check:** the mechanism (1.0xATR bricks, two-box
  reversal, breakout of recorded brick extremes) matches
  the cited Renko sources; the 20-brick Donchian window
  and the shift(1) signal judgement are the brief's.
- **Tests:** 19/19 pass (`python3 -m unittest
  strategies.renko_breakout.test_renko_breakout`).
- **No parameter was tuned to PnL.** The brick size (1.0x),
  level window (20), minimum bricks (5), exits, and risk
  config are fixed from the brief.
