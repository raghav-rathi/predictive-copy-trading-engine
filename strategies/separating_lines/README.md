# Separating Lines (Nison ch. 7, p. 147)

Steve Nison's separating lines (*Japanese Candlestick
Charting Techniques*, 1991, ch. 7, p. 147): a 2-candle
continuation pattern. In an uptrend, a black candle is
followed by a white candle that opens at the SAME open
as the black candle and then closes above that open --
the two lines separate from a common starting point,
and the trend continues. The bearish version mirrors it
in a downtrend.

- **Bullish (continuation of an uptrend), completing
  on bar i:** c1 (i-1) BLACK body >= 0.3 x ATR(14);
  c2 (i) WHITE, |c2 open - c1 open| <= 0.1 x ATR(14),
  close > c1 open. Trend filter: close above SMA(20).
- **Bearish (continuation of a downtrend):** c1 WHITE
  body >= 0.3 x ATR(14); c2 BLACK, |c2 open - c1 open|
  <= 0.1 x ATR(14), close < c1 open. Trend filter:
  close below SMA(20).
- **Entries:** long_entry on a completed bullish
  separating line; short_entry on a completed bearish
  one (executed at the next bar's open).
- **Exits:** long_exit when the close crosses below
  SMA(20); short_exit when it crosses above SMA(20).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.
  Both sides.

Parameters: ATR(14), SMA(20), c1 body 0.3 x ATR, open
tolerance 0.1 x ATR -- all fixed from the brief before
any backtest, none tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Same-open tolerance.** Nison's pattern needs the
  two candles to open at exactly the same price. On 1h
  crypto that essentially never happens -- the open is
  (nearly) the previous close, so an exact repeat open
  would need a zero-move bar in between. The shipped
  rule allows |c2 open - c1 open| <= 0.1 x ATR(14):
  the opens agree within a tenth of an ATR, i.e. the
  two lines still separate from (practically) the same
  point. See CALIBRATION.md for why even this
  tolerance leaves the pattern nearly impossible on 1h
  bars -- the binding constraint is structural, not
  the tolerance value.
- **ATR evaluated at the completing bar.** All
  body-vs-ATR thresholds use atr14[i], the ATR at the
  bar the pattern completes on, rather than each
  candle's own ATR (same convention as
  breakaway_pattern).

Sources: Separating lines, Steve Nison, *Japanese
Candlestick Charting Techniques* (1991), ch. 7, p. 147 --
https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt

Usage:

```python
from strategies.separating_lines import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # long/short on completed separating lines
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30
Hyperliquid 1h (BTC/ETH/HYPE, batch-51 pinned window)
results -- 2 trades, both stopped out, -$218.83
combined -- and CALIBRATION.md for why the pattern
fires only twice in 18,766 bars.
