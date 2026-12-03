"""Know Sure Thing (KST) oscillator indicators.

KST = 1*ROC(10) + 2*ROC(15) + 3*ROC(20) + 4*ROC(30),
where ROC(n) = 100 * (close / close[n bars ago] - 1)
(Martin Pring's weights and ROC lengths; the textbook
version smooths each ROC, here the raw ROCs are used and
the signal line provides the smoothing).
    kst        -- the weighted ROC sum
    kst_signal -- 9-period SMA of KST
    atr        -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. KST is NaN until 30 bars, the signal line until 38.
"""

import pandas as pd

from strategies import base as B

ROC_PERIODS = (10, 15, 20, 30)
WEIGHTS = (1, 2, 3, 4)
SIGNAL_N = 9


def _roc(c, n: int):
    return 100.0 * (c / c.shift(n) - 1.0)


def add_indicators(df: pd.DataFrame, periods=ROC_PERIODS,
                   weights=WEIGHTS, signal_n: int = SIGNAL_N) -> pd.DataFrame:
    df = df.copy()
    kst = sum(w * _roc(df["c"], p) for p, w in zip(periods, weights))
    df["kst"] = kst
    df["kst_signal"] = B.sma(kst, signal_n)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
