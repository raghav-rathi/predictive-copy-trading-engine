"""Arnaud Legoux Moving Average indicators (Legoux & Kouzis-Loukas, 2009).

ALMA(9, offset=0.85, sigma=6) per TA-Lib: with N = 9,
    m = floor(offset * (N-1)) = floor(0.85 * 8) = 6
    s = N / sigma = 9 / 6 = 1.5
    w[i] = exp(-(i - m)^2 / (2 * s^2))   for i = 0..8, i = 0 the OLDEST
    bar in the window
    ALMA = sum(w[i] * close[t-8+i]) / sum(w[i])

The Gaussian window is centred near the newest bars (m = 6 of 8),
so ALMA tracks price closely with little lag while still
smoothing.

Columns:

    alma -- Arnaud Legoux Moving Average(9, 0.85, 6)
    atr  -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i only.
The first valid ALMA value is bar 8.
"""

import numpy as np
import pandas as pd

from strategies import base as B

N = 9
OFFSET = 0.85
SIGMA = 6.0


def alma_weights(n: int = N, offset: float = OFFSET, sigma: float = SIGMA):
    """Gaussian ALMA weights, index 0 = oldest bar in the window."""
    m = int(offset * (n - 1))  # floor for positive offset
    s = n / sigma
    i = np.arange(n, dtype=float)
    return np.exp(-((i - m) ** 2) / (2 * s * s))


def alma(close, n: int = N, offset: float = OFFSET, sigma: float = SIGMA):
    """Arnaud Legoux Moving Average. NaN for the first n-1 bars."""
    close = np.asarray(close, dtype=float)
    m = len(close)
    out = np.full(m, np.nan)
    if m < n or n < 1:
        return out
    w = alma_weights(n, offset, sigma)
    wsum = w.sum()
    conv = np.convolve(close, w[::-1], mode="full")[:m]
    out[n - 1 :] = conv[n - 1 :] / wsum
    return out


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # Pass the module constants explicitly so a sweep can override
    # them (a default-arg binding would freeze the shipped values).
    df["alma"] = alma(df["c"].to_numpy(dtype=float), N, OFFSET, SIGMA)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
