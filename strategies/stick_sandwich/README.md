# Stick Sandwich (Nison bullish reversal)

Steve Nison's Stick Sandwich (Japanese Candlestick
Charting Techniques, 1991) is a bullish reversal
pattern: a black candle, a white candle that recovers
past the first candle's midpoint, then a second black
candle that closes at (very nearly) the first candle's
close. The two matching closes are the "sandwich" --
the market tested the level twice and held it -- and
the matched close becomes support.

- **Decline filter:** close below SMA(20).
- **c1 (i-2):** BLACK, body >= 0.5 x ATR(14).
- **c2 (i-1):** WHITE, close above the midpoint of c1's
  body.
- **c3 (i):** BLACK, |c3 close - c1 close| <= 0.1 x
  ATR(14) (matching closes).
- **Long entry:** the pattern completes on bar i.
- **Long exit:** the close crosses below the
  matched-close support level -- the c1 close, frozen
  at pattern completion and carried forward (column
  `stick_sandwich_support`) until exit or a new pattern
  resets it.
- **Shorts:** none (long only, allow_shorts=False).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: SMA 20, ATR 14, body multiplier 0.5, match
tolerance 0.1 x ATR -- all fixed from the brief before
any backtest, none tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Matching closes are a tolerance, not equality.**
  The textbook pattern has c3 closing exactly at c1's
  close. Exact equality never happens on 1h crypto, so
  "matching" is |c3 close - c1 close| <= 0.1 x ATR(14),
  measured against the ATR at bar i. See
  CALIBRATION.md: the result is sensitive to this
  tolerance (0.05 -> 8 trades, 0.2 -> 65 trades), which
  is a property of the adaptation, not a tuning
  invitation -- the shipped 0.1 is the brief's value.
- **Body-size test uses the ATR at bar i** (the
  pattern-completion bar), the same bar whose ATR the
  match test uses. Using the ATR at c1's own bar would
  be marginally more literal; ATR moves slowly enough
  that the choice is immaterial on this data.
- **The exit cannot fire on the entry bar.** The
  support level is set on the pattern bar itself, and
  the exit requires a cross below a support level that
  was already in force on the prior bar, so an entry
  and an exit never coincide.

Sources: Steve Nison, Japanese Candlestick Charting
Techniques (1991); pattern detail --
https://therighttrader.com/learn/candlestick-patterns/stick-sandwich

Usage:

```python
from strategies.stick_sandwich import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: long on pattern completion
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30
Hyperliquid 1h (BTC/ETH/HYPE, batch-51 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
