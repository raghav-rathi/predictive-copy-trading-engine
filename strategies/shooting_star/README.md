# Shooting Star / Inverted Hammer (Bulkowski; Nison)

Thomas Bulkowski's shooting star / inverted hammer
(Encyclopedia of Candlestick Charts) and Steve
Nison's Japanese Candlestick Charting Techniques
(1991): a candle with a small body in the lower
third of its range, a long upper shadow (>= 2x the
body), and little or no lower shadow. The long upper
shadow is a failed rally -- buyers pushed the price
up and were rejected.

- **Pattern candle (bar i):** body <= 0.30 x range,
  body midpoint in the lower third of the range,
  upper shadow >= 2 x body, lower shadow <= 0.25 x
  body, body >= 0.05 x ATR(14) (a zero-body doji is
  not a shooting star; the floor keeps the shadow
  ratios meaningful).
- **Trend context:** shooting star = pattern bar
  with close above EMA(50) (after a rally) -> SHORT;
  inverted hammer = pattern bar with close below
  EMA(50) (after a decline) -> LONG.
- **Confirmation:** the signal fires on bar i+1
  (the confirmation bar itself): short only if the
  confirmation close is below the star's low; long
  only if it is above the hammer's high.
- **Exits:** the pattern extreme is frozen at
  pattern completion and carried forward (columns
  `shooting_star_long_level` = inverted-hammer low,
  `shooting_star_short_level` = star high). Long
  exits on a close below the long level; short exits
  on a close above the short level.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage
  cap. Two-sided.

Parameters: EMA 50, ATR 14, body max 0.30 x range,
upper shadow 2.0 x body, lower shadow 0.25 x body,
body floor 0.05 x ATR -- all fixed from the brief
before any backtest, none tuned to PnL. WARMUP 60
bars.

Deviations / implementation notes (all documented,
none tuned to PnL):

- **"Small body in the lower third" is quantified.**
  The textbooks describe the shape qualitatively.
  The shipped reading is body <= 0.30 x range with
  the body midpoint in the lower third of the range.
  See CALIBRATION.md: the result is sensitive to
  the body fraction (0.2 -> 24 trades, 0.4 -> 68
  trades), which is a property of the adaptation,
  not a tuning invitation -- every variant loses.
- **Confirmation costs a bar.** The entry signal is
  stamped on the confirmation bar (i+1) and executes
  at bar i+2's open, so the trade enters one bar
  later than a pattern-only entry would. That is
  what the brief requires (confirmation before
  entry) and what the backtest prices.
- **The exit cannot fire on the entry bar.** The
  pattern level is set on the pattern bar, and the
  exit requires a cross beyond a level already in
  force on the prior bar, so an entry and an exit
  never coincide.

Sources: Thomas Bulkowski, Encyclopedia of
Candlestick Charts; Steve Nison, Japanese
Candlestick Charting Techniques (1991) --
https://thepatternsite.com/ShootingStar.html

Usage:

```python
from strategies.shooting_star import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: confirmed star/hammer
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
