# Upside-Gap Two Crows (Nison bearish reversal)

Steve Nison's Upside-Gap Two Crows (Japanese
Candlestick Charting Techniques, 1991, ch. 6) is a
bearish reversal pattern: after a strong white candle,
two black "crows" appear -- the first gapping up and
holding above the white candle's close, the second
opening inside the first crow's body and closing back
into (or through) the white candle. The crows could
not hold the gap, and the close back into the white
candle is the reversal signal.

- **Uptrend filter:** close above SMA(20).
- **c1 (i-2):** WHITE, body >= 0.6 x ATR(14).
- **c2 (i-1):** BLACK, open > c1 close (the "gap"),
  close below its open but still above c1's close
  (holds above c1's close).
- **c3 (i):** BLACK, open inside c2's body (between
  c2's close and c2's open), close < c2 close AND
  close <= c1 close (closes back into / through c1).
- **Short entry:** the pattern completes on bar i.
- **Short exit:** the close crosses above SMA(20).
- **Longs:** none (short only, allow_longs=False).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: SMA 20, ATR 14, body multiplier 0.6 -- all
fixed from the brief before any backtest, none tuned to
PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **The "gap" is an open above the prior close, not a
  session gap.** In Nison's equities context the gap is
  a price gap between sessions. Crypto trades 24/7, so
  there is no session gap; the gap is read as c2
  opening above c1's close (open > prior close), the
  same-session analogue. See CALIBRATION.md for why
  this leg is the binding constraint on 1h crypto.
- **Body-size test uses the ATR at bar i** (the
  pattern-completion bar), the same bar whose ATR the
  other legs are judged against.
- **The exit column fires on any SMA cross.** The
  short_exit column is a plain close-cross-above-SMA(20)
  signal and can fire without a position open (e.g. on
  the pattern's own first candle, whose close crosses
  above the average); the backtest harness only applies
  it while short, so this is harmless and documented
  in the tests.

Sources: Steve Nison, Japanese Candlestick Charting
Techniques (1991), ch. 6. General candlestick-pattern
reference: https://en.wikipedia.org/wiki/Candlestick_pattern

Usage:

```python
from strategies.two_crows import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: short on pattern completion
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30
Hyperliquid 1h (BTC/ETH/HYPE, batch-51 pinned window)
results and CALIBRATION.md for the leg-by-leg
diagnostic of why the pattern never fires.
