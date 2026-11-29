# Percentage Volume Oscillator (PVO)

Classic volume oscillator (Investopedia): PVO measures
whether short-term volume is running above or below
long-term volume, as a percentage of the long-term average.

    PVO = (EMA12(volume) - EMA26(volume)) / EMA26(volume) * 100
    signal line = EMA(9) of PVO

- **Long entry:** PVO crosses above 0 (short-term volume
  overtakes long-term volume).
- **Short entry:** PVO crosses below 0.
- **Long exit:** PVO crosses below its 9-period signal
  line.
- **Short exit:** PVO crosses above its 9-period signal
  line.
- The signal line is used for exit confirmation only, NOT
  for entries (an entries-on-signal-line variant exists
  for diagnostics only -- see CALIBRATION.md; it loses
  roughly twice as much).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, no
  take-profit target, 48-bar max hold, 1% risk/trade, 3x
  leverage cap. Both sides.

Parameters: none tuned -- the 12/26/9 periods and the
zero-cross / signal-line-cross rules are the classic PVO
definition, fixed before any backtest. ATR(14) for risk,
WARMUP 30 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- Where EMA26(volume) == 0, PVO is set to 0 (no division
  by zero); PVO is NaN for the first 25 bars while EMA26
  warms up.
- The signal line is computed as EMA(9) over the PVO
  series from its first valid value onward. A naive
  `ema(PVO, 9)` would stay NaN forever because pandas'
  adjust=False ewm propagates a leading-NaN seed forward
  indefinitely (verified empirically) -- the naive version
  would silently disable every signal-line exit. See
  CALIBRATION.md.

Source: Investopedia, Percentage Volume Oscillator --
https://www.investopedia.com/terms/p/percentage-volume-oscillator-pvo.asp

Usage:

```python
from strategies.pvo import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: zero-cross entries
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the entry-mode diagnostic and the
signal-line implementation correction.
