# Engulfing (Bulkowski bullish/bearish)

Thomas Bulkowski's engulfing pattern (Encyclopedia of
Candlestick Charts; StockCharts candlestick dictionary)
is a two-candle reversal: the second candle's body
completely covers the first candle's body, wiping out
the prior candle's range -- a sharp sentiment flip.

- **Bullish:** c1 red, c2 green, c2 open <= c1 close,
  c2 close >= c1 open, c2 body > c1 body; close below
  EMA(50) (prior downtrend); engulfing-bar volume >
  1.2 x the 20-bar average (through the prior bar).
- **Bearish:** mirror image after an uptrend (close
  above EMA(50)).
- **Long entry:** bullish engulfing completes on bar i.
- **Short entry:** bearish engulfing completes on bar i.
- **Long exit:** bearish engulfing *shape* (no trend
  filter -- see below); **short exit:** bullish
  engulfing *shape*.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: EMA 50, ATR 14, volume average 20, volume
multiplier 1.2 -- all fixed from the brief before any
backtest, none tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **The volume benchmark excludes the engulfing bar.**
  `vol_avg20` is the SMA(20) of volume through the
  prior bar (shifted by one), so the engulfing bar's
  own volume never inflates its own benchmark. The
  brief says "20-bar average" without specifying;
  the prior-bar reading is the literal one.
- **Exits drop the trend filter.** An entry is taken
  in a downtrend, so by construction the close is
  below EMA(50) at entry, and a bearish engulfing
  that reverses the trade will usually print before
  the close has climbed back above EMA(50). Requiring
  the trend filter on the exit would make the exit
  nearly unreachable and leave the trade to the stop
  / trail alone. The exit is the reversal pattern
  itself -- shape plus the same volume filter -- which
  is the point of the signal. See CALIBRATION.md.
- **Body comparison is strict.** The engulfing body
  must be strictly larger than the engulfed body; an
  exact-size engulf (open == prior close and close ==
  prior open) does not fire.
- **The engulf test uses bodies only, not wicks.**
  A green candle whose body covers the red body but
  whose wicks do not cover the red wicks still counts
  -- that is the textbook definition (Bulkowski,
  StockCharts).

Sources: Thomas Bulkowski, Encyclopedia of Candlestick
Charts; StockCharts candlestick dictionary --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_engulfing_pattern

Usage:

```python
from strategies.engulfing import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: two-sided, volume filter on
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
