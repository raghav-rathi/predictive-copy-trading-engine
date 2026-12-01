# VWAP Reclaim (daily-anchored)

VWAP -- volume-weighted average price -- anchored at
each UTC day start is the standard institutional
fair-value benchmark for the day: the cumulative
typical-price x volume divided by cumulative volume
since 00:00 UTC. The prop-trading concept tested here
is the **reclaim**: price spends time on one side of
VWAP and then closes back through it, which is read as
the day's value area accepting the other side.

- **Long entry:** close crosses back ABOVE VWAP after
  the close has been below VWAP for >= 6 bars, while
  VWAP is flat-to-rising over the last 12 bars
  (VWAP[i] - VWAP[i-12] >= -0.1 x ATR(14)).
- **Short entry:** close crosses back BELOW VWAP after
  the close has been above VWAP for >= 6 bars, while
  VWAP is flat-to-falling over the last 12 bars
  (VWAP[i] - VWAP[i-12] <= +0.1 x ATR(14)).
- **Exit:** the opposite reclaim (a short reclaim
  closes a long, and vice versa), behind a 2xATR hard
  stop, a 3xATR chandelier trail, a 3xATR take-profit
  target, and a 120-bar max hold.
- **Two-sided:** allow_longs and allow_shorts both
  true.

Parameters: ATR 14, run length 6 bars, slope window 12
bars, slope tolerance 0.1 x ATR -- all fixed from the
brief before any backtest, none tuned to PnL. WARMUP 60
bars.

Deviations / implementation notes (all documented, none
tuned to PnL):

- **"Flat-to-" is a tolerance, not equality.** The
  brief says VWAP should be "flat-to-rising" /
  "flat-to-falling" over 12 bars. A VWAP that is
  exactly flat for 12 bars is a measure-zero event, so
  "flat" is read as a slope within 0.1 x ATR(14) of
  zero in the favourable direction. See
  CALIBRATION.md: the result moves with this tolerance
  (0.0 -> +$909, 0.25 -> +$1,651), which is a property
  of the filter, not a tuning invitation -- the shipped
  0.1 is the brief's value.
- **The 6-bar run is measured on bars i-6..i-1.**
  The crossing bar i itself is the reclaim; the six
  bars before it must all be strictly on the far side
  of VWAP. A close sitting exactly on VWAP does not
  count toward the run.
- **The slope compares VWAPs across the midnight
  reset.** VWAP[i-12] can belong to the previous UTC
  day when bar i is early in its day. That is the
  literal 12-bar lookback from the brief; the
  alternative (slope only within the current day) would
  leave the first 12 bars of each day unfiltered.
- **The signal exit almost never fires.** On the
  batch-52 window only 5 of 144 exits are signal exits;
  the 2xATR stop and 3xATR target resolve trades first
  (see BACKTEST.md). The opposite-reclaim exit is
  still the documented strategy exit; the risk exits
  are the ones doing the work in practice.

Sources: VWAP definition --
https://www.investopedia.com/terms/v/vwap.asp ;
volume-weighted average price --
https://en.wikipedia.org/wiki/Volume-weighted_average_price

Usage:

```python
from strategies.vwap_reclaim import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # two-sided reclaim entries
```

See BACKTEST.md for the 2026-03-14 -> 2026-12-01
Hyperliquid 1h (BTC/ETH/HYPE, batch-52 pinned window)
results and CALIBRATION.md for the sensitivity check.
