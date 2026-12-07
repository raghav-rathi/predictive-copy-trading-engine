"""Weekend-effect signals: trade ONLY the weekend session.

The harness executes a signal on bar i at bar i+1's open,
so the legs are signalled one bar before they fill:

    long_entry  -- Friday 19:00 bar (weekday 4, hour 19):
                   executed at Friday 20:00 open. Fires
                   only if Friday's return so far
                   (close of the 19:00 bar minus the
                   Friday 00:00 open) is positive.
    short_entry -- same bar, fires only if Friday's
                   return so far is negative. A flat
                   Friday (return exactly 0) trades
                   nothing.
    long_exit   -- Sunday 23:00 bar (weekday 6, hour 23):
                   executed at Monday 00:00 open.
    short_exit  -- same bar.

Volatility filter (fixed from the brief, not tuned): the
weekend is SKIPPED if the signal bar's own 1h range
(high - low) exceeds 2 x ATR(14) at that bar -- a
violent Friday close is a news / liquidation hour, not
a momentum read, and the weekend that follows it is
untradeable at this size. A missing ATR (first 13 bars)
never triggers the skip.

Each entry signal fires on exactly one bar per week by
construction (a single weekday+hour combination), so
there is no re-fire issue -- the documented exception
to the house CROSS-based entry rule, as in
day_of_week_effect. The house 2xATR hard stop / 3xATR
trail sit behind the timed Monday exit, with a 56-bar
max hold (the weekend leg is 52 bars; the hold is a
backstop, not the exit).

Signal columns are boolean, no NaN, no lookahead: the
Friday return uses the Friday 00:00 open and closes
through the 19:00 bar only; the exit uses the bar's own
timestamp only.
"""

import numpy as np
import pandas as pd

RANGE_ATR_MULT = 2.0


def add_signals(
    df: pd.DataFrame,
    range_atr_mult: float = RANGE_ATR_MULT,
) -> pd.DataFrame:
    df = df.copy()
    n = len(df)
    wd = df["weekday"].to_numpy(int)
    hr = df["hour"].to_numpy(int)
    fri_ret = df["fri_ret"].to_numpy(float)
    bar_range = (df["h"] - df["l"]).to_numpy(float)
    atr = df["atr14"].to_numpy(float)

    fri19 = (wd == 4) & (hr == 19)
    sun23 = (wd == 6) & (hr == 23)

    # Volatility filter: skip the weekend when the Friday
    # 19:00 bar's range exceeds 2x ATR(14). A missing ATR
    # (first 13 bars) compares False, so it never skips.
    skip = fri19 & (bar_range > range_atr_mult * atr)

    long_entry = np.zeros(n, dtype=bool)
    short_entry = np.zeros(n, dtype=bool)
    long_entry[:] = fri19 & (fri_ret > 0) & ~skip
    short_entry[:] = fri19 & (fri_ret < 0) & ~skip

    df["long_entry"] = long_entry
    df["short_entry"] = short_entry
    df["long_exit"] = sun23
    df["short_exit"] = sun23
    return df
