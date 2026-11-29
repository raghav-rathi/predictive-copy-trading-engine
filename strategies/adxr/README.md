# ADXR — Wilder Average Directional Movement Rating

Wilder's ADXR trend system, from J. Welles Wilder, "New
Concepts in Technical Trading Systems" (1978). ADXR is the
average of ADX now and ADX 14 bars ago -- a smoothed,
lagged view of trend strength. The system enters on a
directional-movement cross only while ADXR is rising, so a
cross in a stalling trend is skipped; it exits on the
opposite DI cross.

- **Long:** long_entry fires when +DI crosses above -DI
  AND ADXR is rising on that bar (the trend is
  strengthening, not just flipping). long_exit fires on
  -DI crossing above +DI, with no ADXR gate -- get out
  when direction flips.
- **Short:** mirror image -- short_entry on -DI crossing
  above +DI with ADXR rising; short_exit on +DI crossing
  above -DI.
- **ADXR:** ADXR[i] = (ADX[i] + ADX[i-14]) / 2, using
  Wilder ADX(14), +DI(14), -DI(14) from
  `strategies.base.adx`. ADXR is first valid at bar 40
  (ADX valid at bar 26, plus the 14-bar lag); WARMUP is
  40 bars, which covers this exactly (see CALIBRATION.md).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, no
  take-profit target, 48-bar max hold, 1% risk/trade, 3x
  leverage cap. Both sides.
- **Why this is not the other ADX strategies:** the
  existing `adx_di_cross`, `adx_dmi_trend`, and
  `adx_trend_system` strategies trade DI crosses / ADX
  levels directly. This one is the distinct ADXR system:
  the entry gate is the direction of ADXR, not the level
  of ADX.

Parameters: none tuned -- ADX(14), ADXR lag 14, the
rising gate, and the house risk config are fixed from
Wilder (1978) before any backtest. ATR(14) for risk,
WARMUP 40 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- Exits carry no ADXR gate: once in a trade, the opposite
  DI cross exits regardless of whether ADXR is still
  rising. The gate is an entry filter only, per the spec.
- The harness executes a signal on bar i at bar i+1's
  open, so every entry and exit is one bar behind the
  cross that generated it.
- On a clean V-shaped reversal the DI cross fires while
  ADX dips through the flip, so ADXR is falling and the
  gate blocks the entry (pinned by
  `test_cross_on_clean_reversal_is_blocked`). The system
  is deliberately selective: 248 entries vs 1,459 ungated
  DI crosses on the batch-50 window.
- `base.adx` freezes ADX (instead of decaying it) on
  perfectly flat bars, because DX is 0/0 = NaN there.
  Real bars are never perfectly flat; see CALIBRATION.md.

Source: ADXR — J. Welles Wilder, New Concepts in
Technical Trading Systems (1978) --
https://www.investopedia.com/terms/a/adx.asp

Usage:

```python
from strategies.adxr import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: ADXR gate on
# diagnostic only: signals.add_signals(df, adxr_gate=False)
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29
Hyperliquid 1h (BTC/ETH/HYPE, batch-50 pinned window)
results -- combined -$3,070.73 on 248 trades, a loser --
and CALIBRATION.md for the gate on/off diagnostic and
the spec corrections found during implementation.
