# Volatility Contraction Pattern (Minervini VCP)

Mark Minervini's Volatility Contraction Pattern
(Trade Like a Stock Market Wizard, 2013) is a base
that forms inside a Stage 2 uptrend: after a strong
advance, price pulls back several times, each
pullback shallower than the last -- for example 25%,
15%, 8% -- while volume dries up, until the swings
are tight and price breaks out above the pivot (the
high of the last contraction) on rising volume. The
stop sits at the last contraction low.

- **Trend context:** the base forms above a RISING
  50 EMA (EMA50 rising over the last 10 bars).
- **Contractions:** 2-3 successive pullbacks, each
  measured swing-high to pullback-low in percent.
  Contraction means pullback2 < 0.8 x pullback1 AND
  ATR at the second pullback low < ATR at the first
  (a third contraction, if it forms, must pass the
  same test against the second).
- **Long entry:** close above the base high (last
  swing high) with volume > 1.3 x its 20-bar average,
  while the 50 EMA is still rising.
- **Long exit:** close below the base low (last
  contraction low), frozen at the breakout bar and
  carried forward (column `vcp_stop_level`).
- **Shorts:** none (long only, allow_shorts=False).
- **Risk:** 2xATR hard stop, 3xATR chandelier trail,
  target 4xATR (= 2x the stop distance, i.e. 2x risk
  per the brief), 240-bar max hold, 1% risk per
  trade, 3x leverage cap.

Parameters: EMA 50, ATR 14, volume multiplier 1.3,
contraction ratio 0.8, swing-confirmation lag 3 bars
-- all fixed from the brief before any backtest, none
tuned to PnL. WARMUP 120 bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **Swing highs/lows are confirmed with a 3-bar lag.**
  A swing high at bar j is a bar whose high is the max
  of h[j-3..j+3] and strictly above h[j-1]; it is only
  known at bar j+3, when the three confirming bars
  have closed. This is the causal version of the
  textbook "look for the swing high" -- the pattern
  can only be read after the fact, which is also how
  it is traded in practice.
- **Pullbacks must hold (within 1%) above the rising
  50 EMA.** The brief's "base off a rising 50 EMA"
  is read as: a pullback low more than 1% below the
  EMA50 invalidates the anchor. Without this the
  "base" could form anywhere, including in a
  downtrend.
- **The first pullback must be at least 1% deep.**
  Without a floor, 1h noise wiggles qualify as
  "pullbacks" and every micro-range becomes a base.
- **A pending base goes stale 240 bars after its last
  contraction low.** A breakout months after the base
  formed is not a VCP breakout.
- **The brief's stop is a signal exit.** The harness
  only supports ATR-based hard stops, so "stop below
  the base low" is implemented as long_exit on a close
  below the frozen base low, with the house 2xATR
  hard stop behind it. The brief's "target 2x risk"
  is the harness ATR target at 4xATR (twice the 2xATR
  stop distance).
- **A breakout consumes its base.** After a breakout
  the state machine resets, so a base can only fire
  once; a close below the pending base low, or a swing
  high above the base high that closes below it
  (failed-breakout wick), invalidates / re-anchors
  the base.

Sources: Mark Minervini, Trade Like a Stock Market
Wizard (McGraw-Hill, 2013); VCP pattern detail --
https://patternswizard.com/volatility-contraction-pattern/

Usage:

```python
from strategies.volatility_contraction import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # shipped: long on VCP breakout
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check
and the crypto adaptations.
