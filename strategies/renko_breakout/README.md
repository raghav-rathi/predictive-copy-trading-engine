# Renko Brick-Range Breakout (20-Brick Donchian)

Renko bricks of 1.0xATR(14) with the classic two-box reversal
rule, traded as a 20-brick Donchian-style breakout of the
recorded brick extremes. Time is ignored -- only price
movement counts, which is the whole point of Renko: the
bricks filter out chop, and the breakout fires only when
price makes a genuine round trip back through an old brick
extreme.

- **Bricks:** brick size = 1.0 * ATR(14) (causal, per-bar
  ATR). A new brick completes when the close moves >= 1
  brick beyond the edge (the extreme of the current brick
  run); several bricks can complete on one bar. A reversal
  costs two boxes: from an up run the close must fall >= 2
  bricks below the edge before a down brick is drawn, and
  that reversal brick spans one brick below the old top
  (edge moves 2 bricks, exactly one reversal brick is
  recorded). Mirror for a down run. Bricks are contiguous.
- **Levels:** renko_top20 = max of the last 20 completed
  up-brick tops; renko_bot20 = min of the last 20 completed
  down-brick bottoms. Both forward-fill (they only move
  when a brick of that side completes) and are NaN until at
  least 5 bricks of that side exist.
- **Long:** long_entry fires when the close crosses above
  renko_top20.shift(1) -- a breakout above the highest of
  the last 20 up-brick tops, judged against the prior bar's
  level so a bar's own brick can never trigger its own
  breakout.
- **Short:** short_entry fires on the mirror -- the close
  crosses below renko_bot20.shift(1).
- **Exits:** long_exit when the close crosses below
  renko_bot20.shift(1) (the breakout has failed through
  the recent down-brick extreme); short_exit on the mirror
  above renko_top20.shift(1).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, 200-bar
  max hold (a brick breakout is a multi-day swing), 1% risk
  per trade, 3x leverage cap. Both sides.

Parameters: brick 1.0xATR(14), level window 20 bricks,
minimum 5 bricks per side -- all fixed from the brief
before any backtest, none tuned to PnL. ATR(14) for risk,
WARMUP 200 bars (bricks need history to form 20 tops and
bottoms).

## How this differs from strategies/renko_trend

Deliberately different, and not a parameter tweak of it:

| | renko_trend | renko_breakout (this) |
|---|---|---|
| Brick size | 0.5xATR | 1.0xATR |
| Reversal | 1 brick | 2 bricks (classic rule) |
| Signal | direction flip (+1/-1) | 20-brick Donchian breakout of recorded tops/bottoms, vs prior bar's levels |
| Entries | every flip | only after a round trip above an old brick high / below an old brick low |

In a straight uptrend this strategy does not trade: the
top level ratchets up with price and the close never
crosses above the prior bar's level. Entries need a
pullback that freezes the level, then a rally back above
the old brick high.

Sources: Renko charts --
https://patternswizard.com/renko-chart/ ; StockSharp Renko
live charts -- https://doc.stocksharp.com/en/api-examples/1895_Renko_Live_Charts_Pimped

Usage:

```python
from strategies.renko_breakout import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # 20-brick Donchian breakout
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30 Hyperliquid 1h
(BTC/ETH/HYPE, batch-51 pinned window) results and
CALIBRATION.md for the sensitivity check.
