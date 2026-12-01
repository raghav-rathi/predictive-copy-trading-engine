# Morning Star (Bulkowski bullish reversal)

The Morning Star (Bulkowski, thepatternsite.com;
StockCharts candlestick dictionary) is a bullish
3-candle reversal pattern: a long red candle in a
downtrend, a small-bodied "star" that opens below the
first candle's close, then a long green candle that
recovers at least past the first candle's body
midpoint. The star is the market pausing after the
sell-off; the third candle is buyers taking control.

- **Downtrend filter:** close below EMA(50).
- **c1 (i-2):** RED, body >= 0.5 x ATR(14).
- **c2 (i-1):** SMALL body (< 0.5 x ATR(14)), opening
  below c1's close (a gap is NOT required -- 24/7
  crypto rarely gaps).
- **c3 (i):** GREEN, closing at least past the midpoint
  of c1's body.
- **Long entry:** the pattern completes on bar i.
- **Long exit:** the close crosses below the star's low
  (c2's low, frozen at pattern completion and carried
  forward as column `morning_star_support`) -- the
  reversal is invalidated.
- **Shorts:** none (long only, allow_shorts=False).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: EMA 50, ATR 14, body multiplier 0.5 -- all
fixed from the brief before any backtest, none tuned
to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **No gap requirement.** The textbook pattern wants
  c2 to gap below c1. Crypto trades 24/7, so gaps are
  rare; the brief drops the gap and keeps only "c2
  opens below c1's close". See CALIBRATION.md.
- **Body-size tests use the ATR at bar i** (the
  pattern-completion bar). ATR moves slowly enough
  that using c1's own ATR would be immaterial on this
  data.
- **The exit cannot fire on the entry bar.** The star
  low is set on the pattern bar itself, and the exit
  requires a cross below a level that was already in
  force on the prior bar, so an entry and an exit never
  coincide.

Sources: Bulkowski, thepatternsite.com --
https://thepatternsite.com/morningstar.html ;
StockCharts candlestick dictionary --
https://stockcharts.com/school/doku.php?id=chart_analysis:candlestick_patterns

Usage:

```python
from strategies.morning_star import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: long on pattern completion
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
