# Volume Spike (Bulkowski / Williams climax reversal)

A volume climax is a sudden, extreme-volume bar at the
end of a sustained move. Bulkowski's volume-climax
chapter (Encyclopedia of Chart Patterns / 7 Chart
Patterns That Consistently Make Money) treats it as a
reversal marker: the market moves fast in the direction
it was already moving, on heavy volume, then price
retreats. Tom Williams' VSA (Master the Markets) adds
the close-location read: a "climax" bar whose close
rejects one end of its range -- a down bar closing in
the upper half is a selling climax (sellers exhausted),
an up bar closing in the lower half is a buying climax
(buyers exhausted).

- **Climax bar (i):** volume >= 2.5 x its 20-bar
  average AND bar range >= 1.5 x the 20-bar median
  range.
- **Selling climax:** down bar (c < o) closing in the
  UPPER half of its range -> fade long.
- **Buying climax:** up bar (c > o) closing in the
  LOWER half of its range -> fade short.
- **Confirmation:** the next bar (i+1) must close
  beyond the climax bar's midpoint in the fade
  direction. The signal fires on bar i+1 and executes
  at bar i+2's open.
- **Long exit:** the close crosses back below the
  climax bar's low (the fade failed -- new lows), or
  an opposite confirmed buying climax fires.
- **Short exit:** the close crosses back above the
  climax bar's high, or an opposite confirmed selling
  climax fires. The climax extreme is frozen at the
  entry-signal bar and carried forward (columns
  `volume_spike_long_level` /
  `volume_spike_short_level`).
- **Shorts:** yes (two-sided, allow_shorts=True).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: volume multiplier 2.5, range multiplier
1.5, 20-bar volume average, 20-bar median range --
all fixed from the brief before any backtest, none
tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **The fade needs a confirming bar.** The brief
  requires the next bar to confirm in the fade
  direction; the signal therefore fires one bar after
  the climax bar itself, not on it.
- **The volume average includes the climax bar.**
  vol_ma20 is the trailing 20-bar mean including bar
  i, so a climax bar partly raises its own threshold.
  Using the 20 bars strictly before i would lower the
  bar slightly; the shipped reading is the standard
  trailing-average one.
- **The exit cannot fire on the entry bar.** The
  invalidation level is set on the entry-signal bar,
  and exits require a level already in force on the
  prior bar, so an entry and an exit never coincide.

Sources: Thomas N. Bulkowski, Encyclopedia of Chart
Patterns / 7 Chart Patterns That Consistently Make
Money (volume climax); Tom Williams, Master the
Markets (VSA climax bars) --
https://thepatternsite.com/VolumeStudy.html

Usage:

```python
from strategies.volume_spike import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: fade confirmed climaxes
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
