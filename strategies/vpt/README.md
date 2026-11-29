# Volume Price Trend (VPT) — Joseph Granville

A cumulative volume-weighted trend indicator. Each bar adds
volume scaled by that bar's percentage price change, so VPT
rises when price rises on heavy volume and falls when price
falls on heavy volume:

    VPT[0] = 0
    VPT[i] = VPT[i-1] + v[i] * (c[i] - c[i-1]) / c[i-1]

The signal line is EMA(9) of VPT. Trades are the VPT/signal
crosses:

- **Long entry:** VPT crosses above its EMA(9) signal line.
- **Long exit:** VPT crosses below its EMA(9) signal line.
- **Short entry:** VPT crosses below its EMA(9) signal line.
- **Short exit:** VPT crosses above its EMA(9) signal line.

Entries and exits are the same cross events. The harness
executes a signal on bar i at bar i+1's open, so a cross
detected at bar i's close is entered at the next bar's open.
Crosses are single-bar events (`base.crossed_above` /
`crossed_below`), so there is no re-fire while VPT stays on
one side of the signal line.

- **Risk:** 2xATR hard stop, 3xATR chandelier trail, no
  take-profit target, 48-bar max hold, 1% risk/trade, 3x
  leverage cap. Both sides.
- **Indicators:** `vpt`, `vpt_signal` (EMA(9) of VPT),
  `atr14` (Wilder ATR(14) for risk).
- **WARMUP:** 30 bars.

Parameters: none tuned — VPT, the EMA(9) signal line, and
the risk config are fixed from the specification before any
backtest. ATR(14) for risk, WARMUP 30 bars.

Calibration variant (diagnostic only, see CALIBRATION.md):
`add_signals(df, use_zero_line=True)` trades VPT crossing
the zero line instead of the signal EMA; `signal_n` sweeps
the signal EMA length. The shipped config is the EMA(9)
cross.

Sources: Volume Price Trend — Joseph Granville —
https://www.investopedia.com/terms/v/volumepricetrend.asp

Usage:

```python
from strategies.vpt import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: EMA(9) signal crosses
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the signal-line sensitivity checks.
