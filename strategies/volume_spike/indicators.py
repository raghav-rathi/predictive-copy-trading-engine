"""Volume Spike (climax reversal) indicators.

Thomas N. Bulkowski, Encyclopedia of Chart Patterns /
7 Chart Patterns That Consistently Make Money (volume
climax chapter): a climax is a sudden, extreme-volume
bar at the end of a sustained move, after which price
retreats. Tom Williams, Master the Markets (VSA):
a "climax" bar is an ultra-high-volume bar whose close
rejects one end of its range -- selling climax (down
bar closing in the upper half) or buying climax (up
bar closing in the lower half).

Per-bar columns:

    vol_ma20     -- SMA(20) of volume (climax threshold)
    range_med20  -- rolling 20-bar median of bar range
                   (h - l) (climax-size threshold)
    atr14        -- Wilder ATR(14) (risk sizing)

No lookahead: every rolling window uses bars through i
only, including the current bar.
"""

import pandas as pd

from strategies import base as B

VOL_N = 20
RANGE_N = 20
ATR_N = 14


def add_indicators(
    df: pd.DataFrame,
    vol_n: int = VOL_N,
    range_n: int = RANGE_N,
    atr_n: int = ATR_N,
) -> pd.DataFrame:
    df = df.copy()
    df["vol_ma20"] = df["v"].rolling(vol_n, min_periods=vol_n).mean()
    df["range_med20"] = (df["h"] - df["l"]).rolling(
        range_n, min_periods=range_n
    ).median()
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
