# Outside Bar (mother-bar breakout)

Al Brooks' outside bar (Reading Price Charts Bar by Bar;
Larry Williams' outside-bar concept) is a bar that fully
engulfs the prior bar's range -- a volatility expansion
that becomes the "mother bar". The trade is the breakout
of the mother bar's range, in the direction of the trend.

- **Outside bar:** h[i] > h[i-1] and l[i] < l[i-1], with
  range (h[i] - l[i]) >= 1.3 x the median range of the
  prior 20 bars.
- **Mother-bar levels:** the outside bar's high/low are
  frozen at the outside bar and carried forward in the
  `ob_high` / `ob_low` columns until a newer outside bar
  replaces them.
- **Long entry:** the close crosses above the mother high,
  only when the close is above EMA(50).
- **Short entry:** the close crosses below the mother low,
  only when the close is below EMA(50).
- **Long exit:** the close crosses below the mother low
  (failed long breakout).
- **Short exit:** the close crosses above the mother high
  (failed short breakout).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.
  Two-sided.

Parameters: range multiplier 1.3, median window 20 bars,
EMA 50 -- all fixed from the brief before any backtest,
none tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **The size test uses the median of the prior 20 bars,
  not including the outside bar itself.** The outside bar
  is by construction a large bar; including it in its own
  median would inflate the threshold. The median column
  (`med_range20`) is shifted by one bar so the test at bar
  i uses bars i-20..i-1 only.
- **Entries fire on the cross, not on the level.** A
  close above the mother high is the breakout; the entry
  fires on the first bar where the close crosses above
  (and stays out while price remains above), so each
  mother bar yields at most one long entry before the
  level is replaced or the trade exits. The same holds for
  shorts.
- **An entry and its own-side exit can never fire on the
  same bar.** A close cannot be both above the mother high
  and below the mother low.
- **Outside bars are common, so the strategy trades
  often.** 323-339 qualifying outside bars per coin over
  the window (~5% of bars) refresh the mother levels
  constantly; the shipped backtest takes 726 trades
  across the three coins. That frequency is a property of
  the setup as specified, not a bug -- see BACKTEST.md
  for what it costs.

Sources: Al Brooks, Reading Price Charts Bar by Bar; Larry
Williams outside-bar concept; Investopedia outside bar --
https://www.investopedia.com/terms/o/outsidebar.asp

Usage:

```python
from strategies.outside_bar import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: mother-bar breakout
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
