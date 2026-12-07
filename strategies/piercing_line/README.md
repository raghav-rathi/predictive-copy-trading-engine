# Bullish Piercing Line (Nison)

Steve Nison's piercing line (Japanese Candlestick
Charting Techniques, 1991) is a two-candle bullish
reversal: a long red body is followed by a bar that
gaps down below the prior low and then reclaims more
than half the prior body -- sellers pushed lower, then
buyers took the candle back.

- **Prior bar (i-1):** long red body -- close < open;
  body = open - close >= 0.5 x range; range = high -
  low >= 0.5 x ATR(14) (ATR through the prior close).
- **Current bar (i):** open < low of the prior bar
  (gaps down); close > midpoint of the prior bar's
  body ((open + close) / 2 of bar i-1); close > open
  (current bar is green).
- **Entry:** long at the next bar's open. No short
  side (flat otherwise). No pattern exit.
- **Risk:** 1.5xATR hard stop below entry, 24-bar max
  hold, no target, no trail, 1% risk per trade, 3x
  leverage cap.

Parameters: ATR 14, body fraction 0.5, range/ATR
fraction 0.5, stop 1.5xATR, max hold 24 bars -- all
fixed from the brief before any backtest, none tuned
to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **No confirmation bar.** Unlike the hammer, the
  piercing line's second bar is its own confirmation:
  the gap down and the reclaim happen on the same bar.
  The signal fires on bar i and executes at bar i+1's
  open.
- **No pattern exit.** The textbook has no exit other
  than the stop. Exits are the 1.5xATR hard stop and
  the 24-bar time exit only.
- **The range filter uses the prior bar's ATR** (the
  value known when the prior bar closed), so the
  current bar's own range cannot inflate the threshold
  it is tested against.

Sources: Steve Nison, Japanese Candlestick Charting
Techniques (1991); Thomas Bulkowski, Encyclopedia of
Candlestick Charts; StockCharts candlestick dictionary --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_piercing_line

Usage:

```python
from strategies.piercing_line import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # long-only, no pattern exit
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-07
Hyperliquid 1h (BTC/ETH/HYPE, batch-58 pinned window)
results and CALIBRATION.md for the frequency
diagnostic.

## Honest verdict

Net positive (+$288.55 taker / +$296.90 maker combined)
on 5 trades, gross +89.5bp/trade -- but n=5 makes every
aggregate meaningless, and the pattern fires about once
per 5 months per coin (5 signals in 19,270 bars). It is
too rare at 1h to be a program. Documented negative on
frequency; do not graduate, do not loosen the definition
to chase frequency.
