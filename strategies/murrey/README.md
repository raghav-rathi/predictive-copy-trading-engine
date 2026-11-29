# Murrey Math Octave Grid (Gann Eighths)

Murrey Math (T.H. Murrey, 1995), built on Gann's eighths:
price moves inside an octave divided into 8 equal steps.
The frame here is the trailing 64-bar range, split into
8ths. The extremes are faded on rejection; the middle of
the octave is the magnet the trade is ridden toward.

- **Levels:** step = (H64 - L64) / 8; 0/8 = L64 (octave
  bottom, support), 4/8 = (H64 + L64) / 2 (the magnet /
  balance line), 8/8 = H64 (octave top, resistance), plus
  extended levels -2/8 = L64 - 2*step and +2/8 =
  H64 + 2*step (diagnostic context only).
- **Long (bottom fade):** long_entry fires when the close
  crosses back ABOVE the 0/8 level after having closed
  below it within the last 3 bars -- price probed below
  the octave bottom and rejected it.
- **Short (top fade):** short_entry fires on the mirror --
  the close crosses back BELOW the 8/8 level after having
  closed above it within the last 3 bars.
- **Exits:** long_exit when the close crosses above the
  4/8 magnet; short_exit when it crosses below 4/8.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, 48-bar
  max hold (a fade is expected to reach the magnet within
  ~2 days; the hold is a backstop, not the exit), 1% risk
  per trade, 3x leverage cap. Both sides.

Parameters: lookback 64 bars, probe window 3 bars -- both
fixed from the brief before any backtest, none tuned to
PnL. ATR(14) for risk, WARMUP 70 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **The frame is lagged one bar.** The brief defined
  H64/L64 over bars i-63..i, including the current bar.
  With that window a close can never be below 0/8 or above
  8/8 (L64[i] <= l[i] <= c[i] <= h[i] <= H64[i]), so the
  rejection entries could never fire. The levels at bar i
  are therefore the trailing 64-bar range over bars
  i-64..i-1. See CALIBRATION.md for the proof and the
  consequences (the frame ratchets to the probe low/high,
  and the 3-bar probe filter turns out to be redundant --
  the entry is effectively "first close back above the
  trailing 64-bar low after a new low").
- **No octave rounding.** Classic Murrey Math rounds the
  octave to a standard frame; per the brief the raw 64-bar
  range is the frame.

Sources: Murrey Math, T.H. Murrey (1995), Gann eighths --
https://www.mql5.com/en/blogs/post/770790

Usage:

```python
from strategies.murrey import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: fade 0/8 and 8/8 on rejection
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the spec corrections and the
touch-only diagnostic.
