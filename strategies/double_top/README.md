# Double Top (M-pattern) short (Bulkowski; Investopedia)

Thomas Bulkowski's double top (Encyclopedia of Chart
Patterns) and Investopedia's "Double Top": price
tests a resistance level twice, fails both times, and
then breaks the neckline -- the trough between the
two tops -- on the way down. The second failure is
the tell; the neckline break is the trigger.

- **Swing highs:** a bar j is a pivot high when its
  high is strictly greater than every high in the 5
  bars before and the 5 bars after it (10-bar
  fractal). A pivot is only *confirmed* -- and only
  usable -- on bar j+5, once all 5 following bars
  are known. No lookahead: the detector loop only
  ever reads pivots with index <= i-5 while
  processing bar i.
- **Double top:** two confirmed pivots whose highs
  are within 2% of each other, separated by >= 10
  bars, with the pullback trough between them
  (lowest low from the first pivot to the second) at
  least 1.5 x ATR deep below the higher top.
- **Rejection at the second top:** the second pivot
  bar must be a rejection candle -- upper shadow >=
  body, close in the lower half of its range, and
  upper shadow >= 0.25 x ATR.
- **Entry:** short on the first bar after the
  pattern arms on which the close crosses below the
  neckline (the trough low). One short per pattern;
  the pattern is consumed on entry.
- **Invalidation:** if the close rises above the
  second top before the neckline breaks, or a later
  pivot prints more than 2% above the second top,
  the armed pattern is discarded.
- **Exits:** the pattern height (higher top minus
  neckline) projected down from the neckline is the
  target; short_exit fires on a close at/below the
  target or on a close above the second top
  (invalidation). Both levels are frozen at entry
  and carried forward (columns `double_top_target`,
  `double_top_top`).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  120-bar max hold, 1% risk per trade, 3x leverage
  cap. Short only.

Parameters: fractal half-width 5, top tolerance 2%,
minimum separation 10 bars, trough depth 1.5 x ATR,
rejection shadow 0.25 x ATR -- all fixed from the
brief before any backtest, none tuned to PnL. WARMUP
60 bars.

Deviations / implementation notes (all documented,
none tuned to PnL):

- **The hard stop is 2xATR, not "above the second
  top".** The brief says stop above the second top,
  but the harness stop is ATR-based, not
  level-based. The pattern invalidation (close above
  the second top) is enforced as a signal exit
  instead. On these patterns the entry is below the
  neckline, so 2xATR from entry is usually at or
  above the second top anyway.
- **The neckline break must happen after the second
  top confirms.** The second pivot is only known on
  bar j+5. If price already broke the neckline
  before confirmation, the pattern does not fire --
  the break is only recognized on a close below the
  neckline on a bar after the pattern arms. This is
  the conservative reading of "short on close below
  the neckline after the second top confirms".
- **The trough is the lowest low from the first
  pivot bar through the second pivot bar,
  inclusive.** The first pivot bar's own low can be
  the trough in a shallow pullback; that is the
  literal reading of "pullback trough between them"
  on a fractal detector.
- **The exit cannot fire on the entry bar.** The
  target/top levels are set on the entry bar, and
  the exit requires a cross beyond a level already
  in force on the prior bar, so an entry and an exit
  never coincide.

Sources: Thomas Bulkowski, Encyclopedia of Chart
Patterns; Investopedia, "Double Top" --
https://www.investopedia.com/terms/d/doubletop.asp

Usage:

```python
from strategies.double_top import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: short on neckline break
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
