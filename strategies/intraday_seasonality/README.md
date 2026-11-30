# Intraday Seasonality (Walk-Forward Hour-of-Day)

QuantPedia's Bitcoin seasonality note finds hourly returns
are not uniform across the UTC day (22:00/23:00 UTC
strongest, 03:00/04:00 weakest); Hansen et al. (2021) find
the same kind of hour-of-day periodicity in crypto
volatility and liquidity. This strategy trades that
seasonality -- but it never hard-codes QuantPedia's hours.
It learns the strong and weak hours from trailing data,
re-ranked every bar:

- **Hour means:** for each UTC hour h in 0..23, the
  trailing 720-bar (30-day) mean log-return over bars whose
  hour is h. Built from 24 masked return columns (r where
  hour == h, else NaN) with a rolling 720-bar mean.
- **Ranks:** the 24 hours are ranked each bar (rank 1 =
  highest trailing mean return); ties break by hour order,
  so the top-6 and bottom-6 sets always have exactly 6
  members once all means are valid.
- **Long:** long_entry fires on the bar BEFORE a top-6 hour
  when the current hour is NOT in the top-6 -- so the
  harness (executes at the next bar's open) enters exactly
  at the target hour's open. The position lasts the run of
  top-6 hours.
- **Long exit:** long_exit fires on the bar before a
  non-top-6 hour when the current hour IS in the top-6
  (the strong run is over).
- **Short:** short_entry / short_exit mirror with the
  bottom-6 (rank >= 19) -- enter before a run of weak
  hours, exit when it ends.
- **Risk:** 2xATR hard stop, 3xATR chandelier trail, 24-bar
  max hold (a position is meant to last one run of top-6 /
  bottom-6 hours, at most a day; the hold is a backstop),
  1% risk per trade, 3x leverage cap. Both sides.

Parameters: lookback 720 bars (30 days), min_periods 10
(see CALIBRATION.md for why the brief's 240 is corrected),
top/bottom set size 6 -- all fixed from the brief before
any backtest, none tuned to PnL. WARMUP 780 bars (720-bar
lookback + margin).

## What the trailing means actually pick

Computed from the data (bars where each hour is in the
top-6, warmup onward; full counts in CALIBRATION.md): the
learned hours are NOT QuantPedia's 22:00/23:00. On BTC the
most-picked top-6 hours are 14:00, 11:00 and 08:00 UTC
(each in the top-6 on ~52% of bars) and the least-picked
are 18:00 (1.8% of bars) and 05:00. ETH agrees on 11:00
(62% of bars) but HYPE's most-picked hours are 00:00,
06:00 and 10:00 -- a different set. The learned
seasonality is coin-specific and slow-moving (30-day
window), which is part of why the backtest loses: see
BACKTEST.md.

Sources: QuantPedia, "The Seasonality of Bitcoin" --
https://quantpedia.com/the-seasonality-of-bitcoin/?a=6080 ;
Hansen et al., periodicity in crypto volatility/liquidity
-- https://arxiv.org/html/2109.12142v2 ; Baur et al. 2019,
Finance Research Letters --
https://doi.org/10.1016/j.frl.2019.04.023

Usage:

```python
from strategies.intraday_seasonality import indicators, signals, risk

df = indicators.add_indicators(df)
sig = signals.add_signals(df)  # long top-6 runs, short bottom-6 runs
```

See BACKTEST.md for the 2026-03-14 -> 2026-11-30 Hyperliquid 1h
(BTC/ETH/HYPE, batch-51 pinned window) results and
CALIBRATION.md for the spec correction, the learned hours,
and the sensitivity check.
