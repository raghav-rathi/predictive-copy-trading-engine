"""Z-score mean reversion indicators (plain price-vs-SMA(20) z-score).

    z = (close - SMA(20) of close) / rolling sample std(20) of close

(pandas rolling std, ddof=1). No Bollinger-band framing, no extra
filter — the z-score itself is the whole indicator.

Columns:
    zscore -- price in standard deviations from its 20-bar mean
    atr    -- Wilder ATR(14) for the risk layer

NaN until 20 bars; when the rolling std is 0 (flat prices) the
z-score is NaN and no signal fires (unlike strategies/zscore_reversion,
which fills a zero-std z-score with 0.0).

No lookahead: every value on bar i uses closes through bar i only.
"""

import numpy as np
import pandas as pd

from strategies import base as B

Z_N = 20


def add_indicators(df: pd.DataFrame, n: int = Z_N) -> pd.DataFrame:
    df = df.copy()
    mid = B.sma(df["c"], n)
    sd = df["c"].rolling(n, min_periods=n).std()
    df["zscore"] = (df["c"] - mid) / sd.replace(0, np.nan)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
