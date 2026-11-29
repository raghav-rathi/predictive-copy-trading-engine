# Yang-Zhang Volatility Expansion

Yang & Zhang (2000) realized volatility: the range of a bar
carries more information about its variance than the close
alone, and the overnight gap carries information the
intraday range misses. When realized volatility expands
above its slow baseline, trade the expansion in the
direction of the EMA(20) trend.

- **Overnight term (per bar):** ln(O[i] / C[i-1])^2, clipped
  at >= 0. Uses only the previous bar's close, known by
  bar i.
- **Open-to-close term (per bar):** ln(C[i] / O[i])^2,
  clipped at >= 0.
- **Rogers-Satchell term (per bar):** ln(H[i]/C[i]) *
  ln(H[i]/O[i]) + ln(L[i]/C[i]) * ln(L[i]/O[i]), clipped
  at >= 0.
- **yz_var:** rolling 20-bar mean of the overnight term +
  k * (rolling 20-bar mean of the open-to-close term) +
  (1 - k) * (rolling 20-bar mean of the Rogers-Satchell
  term), with k = 0.34 / (1.34 + (n+1)/(n-1)) = 0.13904433921653034
  for n = 20; clipped at >= 0 before the square root.
- **yz_vol:** sqrt(yz_var) -- NOT annualized, matching the
  raw per-bar vol scale of the GK/Parkinson siblings so
  the SMA comparison is apples-to-apples.
- **yz_vol_sma:** SMA(yz_vol, 60) -- the slow volatility
  baseline
- **ema20:** EMA(close, 20) -- trend direction filter
- **Long:** yz_vol crosses ABOVE yz_vol_sma AND close > ema20
- **Short:** yz_vol crosses ABOVE yz_vol_sma AND close < ema20
- **Exit:** yz_vol crosses back BELOW yz_vol_sma (volatility
  contraction ends either side's trade), or the close crosses
  the wrong side of EMA(20). 2xATR hard stop, 3xATR trail,
  72-bar max hold behind them.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, 72-bar
  max hold, 1% risk/trade, 3x leverage

Parameters: vol window 20 bars, vol-SMA length 60 bars,
EMA(20), ATR(14) for risk. Entries are CROSS-based
(crossed_above on yz_vol vs yz_vol_sma), never level
conditions -- a level condition would re-fire every bar
volatility sat above its baseline. The EMA(20) filter is a
level condition on the close, but it only gates the
cross-based vol trigger; it never fires an entry on its own.

Deviations / implementation notes (all documented, none
tuned to PnL):

- The vol cross is the entry trigger; the close-vs-EMA20
  test is a same-bar gate, not a cross. Requiring a fresh
  EMA cross as well would be a different (stricter) strategy.
- A volatility contraction (cross below the SMA) exits both
  sides: the setup is "volatility is expanding", and once it
  stops expanding the trade is over regardless of direction.
- The per-bar variance terms are clipped at zero BEFORE the
  20-bar average, per the brief (same convention as the
  Garman-Klass build); clipping the average instead would
  let negative bars drag the estimate.
- k is evaluated at the passed vol window
  (`yang_zhang_k(n)`); the shipped n = 20 gives
  k = 0.13904433921653034. Bar 0's overnight term is NaN
  (no previous close), so yz_vol first becomes valid at
  bar 20 -- one bar later than the GK vol. See
  CALIBRATION.md for both points.

Sources: Yang & Zhang (2000), "Drift-Independent Volatility
Estimation Based on High, Low, Open, and Close Prices" --
https://www.luxalgo.com/library/concept/yang-zhang-estimator/
and https://docs.wickra.org/Indicators/Indicator-YangZhangVolatility

Sibling: garman_klass_volatility and parkinson_volatility
use the identical trade structure with the Garman-Klass
(1980) and Parkinson (1980) estimators in place of
Yang-Zhang; see BACKTEST.md for the head-to-head
comparison on the same batch-50 window.

Usage:

```python
from strategies.yang_zhang import indicators, signals, risk

df = indicators.add_indicators(df)  # vol_window=20, vol_sma=60 default
sig = signals.add_signals(df)
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the spec corrections found during
implementation.
