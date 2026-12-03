"""Hurst exponent regime filter signals.

EMA(12)/EMA(26) cross is the trigger; the Hurst regime
decides the direction:

- Trend regime (H > 0.55): trade the cross — long on cross
  up, short on cross down.
- Mean-reversion regime (H < 0.45): fade the cross — long on
  cross down, short on cross up.
- Dead zone (0.45 <= H <= 0.55): no entries.

Exits are the cross opposite to the one that entered the
trade, in the same regime: a trend long (entered on cross
up) exits on cross down; a mean-reversion long (entered on
cross down) exits on cross up. In practice long_exit is the
same boolean as short_entry and short_exit the same as
long_entry — the exit is the mirror trade's entry signal.
If the regime drifts into the dead zone while a trade is
open, no signal exit fires and the harness stop / trail /
max-hold closes the trade.

All conditions read bar-i closes; the harness executes at bar
i+1's open. Boolean columns, no NaN, no lookahead.
"""

import pandas as pd

from strategies.base import crossed_above, crossed_below


def add_signals(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    cross_up = crossed_above(df["ema_fast"], df["ema_slow"])
    cross_down = crossed_below(df["ema_fast"], df["ema_slow"])
    trend = df["trend_regime"].fillna(False)
    mr = df["mr_regime"].fillna(False)

    long_entry = ((trend & cross_up) | (mr & cross_down)).fillna(False).astype(bool)
    short_entry = ((trend & cross_down) | (mr & cross_up)).fillna(False).astype(bool)

    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    # Exit = the cross opposite to the entry cross, same regime.
    df["long_exit"] = short_entry
    df["short_exit"] = long_entry
    return df
