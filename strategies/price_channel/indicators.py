"""Price Channel breakout indicators.

20-bar Donchian channel, shifted one bar so the channel used on
bar i is built from bars i-20..i-1 only (the current bar's high/low
must not be in its own breakout test — otherwise a close could
never exceed the channel high). Columns:

    channel_high -- highest high of the prior 20 bars
    channel_low  -- lowest low of the prior 20 bars
    channel_mid  -- (channel_high + channel_low) / 2, the exit line
    atr          -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses bars through i-1 only
for the channel. The channel is NaN until bar 20.
"""

import pandas as pd

from strategies import base as B

N = 20


def add_indicators(df: pd.DataFrame, n: int = N) -> pd.DataFrame:
    df = df.copy()
    ch = B.donchian(df["h"], df["l"], n)
    df["channel_high"] = ch[f"donchian_high_{n}"].shift(1)
    df["channel_low"] = ch[f"donchian_low_{n}"].shift(1)
    df["channel_mid"] = (df["channel_high"] + df["channel_low"]) / 2
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
