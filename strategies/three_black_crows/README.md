# Three Black Crows (short only)

Classic Three Black Crows candlestick pattern (Nison):
three consecutive long-bodied down candles, closes
strictly descending, each of the 2nd and 3rd opening
within the prior candle's body. SHORT on the 3rd crow's
close; exit on the first bullish close.

- **Long-bodied down candle:** close < open AND body
  (O−C) >= 60% of the bar's range (H−L), AND the close
  sits in the bottom 25% of the range (C − L <=
  0.25*(H−L)). A zero-range bar (H == L) is never a
  crow.
- **Three Black Crows ending at bar i:** bars i−2, i−1,
  i are each long-bodied down candles, AND each closes
  below the prior close (C[i] < C[i−1] < C[i−2]), AND
  each of bars i−1 and i opens within the prior candle's
  body (min(C[i−1],O[i−1]) <= O[i] <=
  max(C[i−1],O[i−1]), inclusive bounds).
- **short_entry** fires on bar i, the 3rd crow's close
  (the harness executes at bar i+1's open).
- **short_exit** fires on the first subsequent bar with
  a bullish close (C > O).
- **No longs:** long_entry / long_exit are always False.

- **Risk:** 2xATR hard stop, 3xATR chandelier trail, no
  take-profit target, 24-bar max hold, 1% risk/trade,
  3x leverage cap. ATR(14) for risk, WARMUP 10 bars.

Parameters: none tuned — the body 60%, close-in-bottom-
25%, opens-within-body, and descending-close rules are
fixed from the pattern definition before any backtest.
A relaxed variant without the opens-within-body rule
exists as a diagnostic (`add_signals(df,
require_open_within_body=False)`); the shipped config
keeps the rule (see CALIBRATION.md).

Sources: Three Black Crows — classic candlestick pattern
(Nison) — https://www.investopedia.com/terms/t/three-black-crows.asp

Usage:

```python
from strategies.three_black_crows import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: strict pattern, short only
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-29 Hyperliquid 1h
(BTC/ETH/HYPE, batch-50 pinned window) results and
CALIBRATION.md for the pattern-frequency diagnostic and
the relaxed-variant check. Short version of the result:
the strict pattern fired only 9 times in ~8.5 months
across three coins and lost -$185.77 combined — too
rare to matter and negative on the only sample it
produced.
