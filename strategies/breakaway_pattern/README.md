# Breakaway Pattern (Nison ch. 8)

Steve Nison's breakaway (*Japanese Candlestick Charting
Techniques*, 1991, ch. 8): a 5-candle reversal pattern.
Four candles grind one way -- the first long-bodied,
then two small slowing candles that keep making new
lows -- and the fifth is a strong candle in the opposite
direction that closes back into the gap zone. The
exhaustion (small bodies, slowing closes) plus the sharp
reversal is the signal that the move is over.

- **Bullish (reverses a decline), completing on bar i:**
  c1 (i-4) BLACK body >= 0.8 x ATR(14); c2 (i-3) BLACK,
  open < c1 close (gaps down), close < c1 close;
  c3 (i-2) BLACK, close < c2 close, body <= 0.5 x c1
  body; c4 (i-1) BLACK, close < c3 close, body <= 0.5 x
  c1 body; c5 (i) WHITE body >= 0.6 x ATR(14), close >
  c2 close. Trend filter: close below SMA(20).
- **Bearish (reverses a rise):** the exact mirror --
  white c1 >= 0.8 ATR, white c2 gapping up, small white
  c3/c4 rising, black c5 >= 0.6 ATR closing below c2's
  close. Trend filter: close above SMA(20).
- **Entries:** long_entry on a completed bullish
  breakaway; short_entry on a completed bearish one
  (executed at the next bar's open).
- **Exits:** long_exit when the close crosses above
  SMA(20); short_exit when it crosses below SMA(20).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.
  Both sides.

Parameters: ATR(14), SMA(20), c1 body 0.8 x ATR,
c5 body 0.6 x ATR, small-body fraction 0.5 -- all fixed
from the brief before any backtest, none tuned to PnL.
WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Gap adaptation.** Nison's pattern is defined on
  daily bars with real session gaps: c2 "gaps down"
  below c1's close. On 24/7 1h crypto there are no
  session gaps, so a gap is read as the open printing
  below the prior close (c2 open < c1 close). On
  continuous trading that is the same price action --
  the market opened the new bar below where the last
  one closed. See CALIBRATION.md.
- **ATR evaluated at the completing bar.** All
  body-vs-ATR thresholds use atr14[i], the ATR at the
  bar the pattern completes on, rather than each
  candle's own ATR. ATR(14) moves slowly, so the
  difference is negligible, and it keeps the rule a
  pure function of the 5-candle window plus atr14[i].

Sources: Breakaway pattern, Steve Nison, *Japanese
Candlestick Charting Techniques* (1991), ch. 8 --
https://archive.org/stream/JapaneseCandlestickChartingTechniques2ndEditionSteveNison/Japanese%20Candlestick%20Charting%20Techniques%2C%202nd%20Edition%2C%20Steve%20Nison_djvu.txt

Usage:

```python
from strategies.breakaway_pattern import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # long/short on completed breakaways
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30
Hyperliquid 1h (BTC/ETH/HYPE, batch-51 pinned window)
results -- 5 trades, all wins, +$270.55 combined, a
sample far too small to claim an edge -- and
CALIBRATION.md for the gap adaptation and the c5-body
sensitivity check.
