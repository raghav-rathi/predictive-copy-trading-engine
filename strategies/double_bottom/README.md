# Double Bottom (Bulkowski W-pattern reversal)

Thomas Bulkowski's double bottom (Encyclopedia of Chart
Patterns, 2nd ed.) is a bullish reversal: price tests a
low twice, rebounds between the tests, then breaks above
the rebound peak (the neckline). The two tests are the
"W"; the neckline break is the entry.

- **Swing low:** a new 10-bar low -- bar i's low is the
  minimum of the trailing 10 bars and strictly below the
  prior 10-bar minimum. (A centered fractal window would
  peek 10 bars ahead; the trailing definition is known at
  the close of bar i.)
- **Bottom 1 / bottom 2:** two swing lows >= 10 bars
  apart with |low2 - low1| / low1 <= 2%.
- **Rebound:** the highest high strictly between the two
  bottoms (the neckline) sits >= 1.5 x ATR(14) above the
  lower bottom.
- **Second-bottom rejection:** the second bottom's bar
  closes in the upper half of its range.
- **Long entry:** the first hourly close above the
  neckline after the second bottom confirms, within 40
  bars of it.
- **Long exit:** a close below the second-bottom low (the
  pattern stop) or a close above the projected target
  (neckline + pattern height). The exit level must already
  have been in force on the prior bar and can never fire
  on an entry bar.
- **Pattern state:** the most recent confirmed pattern's
  neckline / bottom / target are carried forward in the
  `db_neckline`, `db_bottom`, `db_target` columns. A newer
  swing low that pairs with the previous bottom replaces
  the pattern; a swing low more than 2% below the current
  pattern's bottom invalidates it.
- **Shorts:** none (long only, allow_shorts=False).
- **Risk:** 4xATR hard stop (sized to the median pattern
  height, see CALIBRATION.md), 3xATR chandelier trail,
  240-bar max hold, 1% risk per trade, 3x leverage cap.

Parameters: swing window 10, low tolerance 2%, minimum
separation 10 bars, rebound peak 1.5 x ATR(14), freshness
40 bars -- all fixed from the brief before any backtest,
none tuned to PnL. WARMUP 60 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Swing lows are trailing new-lows, not centered
  fractals.** The textbook fractal low (lowest low of the
  5 bars either side) cannot be known until 5 bars after
  the fact. The trailing 10-bar new-low definition is
  knowable at the close and is the standard no-lookahead
  substitute; the 10-bar window also makes the >= 10-bar
  separation requirement nearly automatic for near-equal
  lows.
- **The pattern stop and target are close-based signal
  exits, not harness exits.** The harness stop/target are
  fixed ATR multiples; the pattern stop (second-bottom
  low) and target (neckline + height) vary per pattern, so
  they are implemented as `long_exit` signals. The 4xATR
  harness stop is a backstop sized to the median pattern
  height (~3.9x ATR on this window).
- **The bottom-break exit almost never fires.** The 4xATR
  stop sits at about the same distance as the pattern
  bottom and triggers intrabar first, and a swing low
  more than 2% below the bottom invalidates the pattern
  and clears the level. All 28 signal exits in the shipped
  backtest are target hits; the losers exit on the stop.
  See BACKTEST.md.
- **The exit can never fire on the entry bar.** Both exit
  legs require the level to have been in force on the
  prior bar and are blocked on a bar where an entry fires,
  so a one-bar jump straight through the target cannot
  enter-and-exit on the same bar.

Sources: Thomas Bulkowski, Encyclopedia of Chart Patterns
(2nd ed.); Investopedia double-bottom --
https://www.investopedia.com/terms/d/doublebottom.asp

Usage:

```python
from strategies.double_bottom import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: long on neckline break
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
