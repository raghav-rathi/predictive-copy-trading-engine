# Evening Star (Bulkowski bearish reversal)

The Evening Star (Bulkowski, thepatternsite.com;
StockCharts candlestick dictionary) is a bearish
3-candle reversal pattern, the exact mirror of the
Morning Star: a long green candle in an uptrend, a
small-bodied "star" that opens above the first
candle's close, then a long red candle that falls at
least past the first candle's body midpoint. The star
is the market pausing after the rally; the third
candle is sellers taking control.

- **Uptrend filter:** close above EMA(50).
- **c1 (i-2):** GREEN, body >= 0.5 x ATR(14).
- **c2 (i-1):** SMALL body (< 0.5 x ATR(14)), opening
  above c1's close (a gap is NOT required -- 24/7
  crypto rarely gaps).
- **c3 (i):** RED, closing at least past the midpoint
  of c1's body.
- **Short entry:** the pattern completes on bar i.
- **Short exit:** the close crosses above the star's
  high (c2's high, frozen at pattern completion and
  carried forward as column
  `evening_star_resistance`) -- the reversal is
  invalidated.
- **Longs:** none (short only, allow_longs=False).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: EMA 50, ATR 14, body multiplier 0.5 -- all
fixed from the brief before any backtest, none tuned
to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **No gap requirement.** The textbook pattern wants
  c2 to gap above c1. Crypto trades 24/7, so gaps are
  rare; the brief drops the gap and keeps only "c2
  opens above c1's close". See CALIBRATION.md.
- **Body-size tests use the ATR at bar i** (the
  pattern-completion bar). ATR moves slowly enough
  that using c1's own ATR would be immaterial on this
  data.
- **The exit cannot fire on the entry bar.** The star
  high is set on the pattern bar itself, and the exit
  requires a cross above a level that was already in
  force on the prior bar, so an entry and an exit never
  coincide.

Sources: Bulkowski, thepatternsite.com --
https://thepatternsite.com/eveningstar.html ;
StockCharts candlestick dictionary --
https://stockcharts.com/school/doku.php?id=chart_analysis:candlestick_patterns

Usage:

```python
from strategies.evening_star import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: short on pattern completion
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
