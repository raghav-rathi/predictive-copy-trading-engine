# Hammer / Hanging Man (Nison)

Steve Nison's hammer (Japanese Candlestick Charting
Techniques, 1991) is a single-candle reversal: a small
body at the top of the range with a long lower shadow --
the market sold off hard intraday and buyers reclaimed
almost all of it. The same shape after a rally is a
hanging man, and means the opposite.

- **Shape (bar i-1):** range = high - low > 0; body =
  |close - open|; lower shadow = min(open, close) -
  low >= 2 x body; upper shadow = high - max(open,
  close) <= 0.1 x range (little/no upper shadow);
  body in the upper third: min(open, close) >= low +
  (2/3) x range.
- **Hammer:** shape and close below EMA(50) (decline)
  = long candidate.
- **Hanging man:** shape and close above EMA(50)
  (rally) = short candidate.
- **Confirmation (bar i):** long entry only if
  close[i] > high[i-1]; short entry only if close[i] <
  low[i-1]. The signal fires on the confirmation bar
  and executes at the next bar's open.
- **Long exit:** confirmed hanging-man shape (no
  trend filter -- see below); **short exit:** confirmed
  hammer shape.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: EMA 50, ATR 14, lower-shadow multiplier
2.0, upper-shadow fraction 0.1, upper-third 2/3 -- all
fixed from the brief before any backtest, none tuned to
PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Confirmation costs a bar.** The entry signal fires
  on the confirmation bar (i), not the shape bar (i-1),
  and executes at bar i+1's open. That is the price of
  the confirmation the brief requires -- an unconfirmed
  hammer would enter a bar earlier but would also fire
  on every intraday washout that never follows through.
- **A doji-shaped hammer counts.** With body 0, the
  lower-shadow test (>= 2 x 0) is trivially true, but
  the upper-third and upper-shadow tests still bind --
  it is a dragonfly doji, the same family as the hammer.
- **Exits drop the trend filter.** An entry is taken
  in a decline, so a hanging-man shape that reverses
  the trade will usually print before its close has
  climbed above EMA(50). The exit is the confirmed
  opposite shape itself. In practice the exit barely
  fires at all (5 of 116 exits in the backtest) -- the
  trades live and die by the stop/trail, not the
  pattern exit. See BACKTEST.md.
- **The upper-third test is nearly redundant** given
  the other two shape tests (see CALIBRATION.md), but
  it is part of the textbook definition and is kept.

Sources: Steve Nison, Japanese Candlestick Charting
Techniques (1991); Thomas Bulkowski, Encyclopedia of
Candlestick Charts; StockCharts candlestick dictionary --
https://school.stockcharts.com/doku.php?id=chart_analysis:candlestick_hammer

Usage:

```python
from strategies.hammer import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: two-sided, confirmed
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
