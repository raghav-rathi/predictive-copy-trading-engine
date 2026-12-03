"""Rolling VWAP bands indicators.

24-bar (24h on 1h bars) rolling VWAP from typical price and
volume, with bands at VWAP +/- 1.5 standard deviations of
(close - VWAP) over the same 24 bars. The band width adapts:
in a quiet tape the deviation is small and the bands hug VWAP;
in a volatile tape they widen.

Columns:

    vwap       -- 24-bar rolling volume-weighted average price
    vwap_dev   -- close - vwap
    vwap_dev_sd -- rolling 24-bar std of vwap_dev
    vwap_upper -- vwap + 1.5 * vwap_dev_sd
    vwap_lower -- vwap - 1.5 * vwap_dev_sd
    atr        -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses bars through bar i
only. VWAP is NaN until 24 bars; the deviation std needs 24
valid deviations, so the bands are NaN until bar 46.
"""

import pandas as pd

from strategies import base as B

WINDOW = 24
K = 1.5


def add_indicators(df: pd.DataFrame, window: int = WINDOW,
                   k: float = K) -> pd.DataFrame:
    df = df.copy()
    tp = (df["h"] + df["l"] + df["c"]) / 3
    pv = tp * df["v"]
    cum_pv = pv.rolling(window, min_periods=window).sum()
    cum_v = df["v"].rolling(window, min_periods=window).sum()
    df["vwap"] = cum_pv / cum_v.replace(0, float("nan"))
    df["vwap_dev"] = df["c"] - df["vwap"]
    df["vwap_dev_sd"] = df["vwap_dev"].rolling(window, min_periods=window).std()
    df["vwap_upper"] = df["vwap"] + k * df["vwap_dev_sd"]
    df["vwap_lower"] = df["vwap"] - k * df["vwap_dev_sd"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
