"""Kalman filter trend following indicators.

A 1-D Kalman filter treats the close as a noisy observation
of a latent price level that follows a random walk:

    x_t = x_{t-1} + w,  w ~ N(0, Q)   (state transition)
    z_t = x_t + v,      v ~ N(0, R)   (observation)

with Q = 0.01 and R = 1.0 fixed a priori. The filter is
linear, so its steady-state gain is scale-free: solving
P = P*R/(P+R) + Q gives P ~ 0.10 and K = P/(P+R) ~ 0.09,
i.e. the filtered line behaves like a ~21-bar EMA smoother
regardless of the coin's price scale. The filter is
initialised at x0 = first close, P0 = 1.0.

Columns:

    kalman      -- filtered price level
    kalman_sma  -- 20-bar SMA of the filtered price
    atr -- Wilder ATR(14) for the risk layer

No lookahead: the filter on bar i uses closes through bar i
only. The SMA is NaN until 20 bars.
"""

import numpy as np
import pandas as pd

from strategies import base as B

Q = 0.01
R = 1.0
P0 = 1.0
SMA_N = 20


def kalman_filter(c: pd.Series, q: float = Q, r: float = R,
                  p0: float = P0) -> pd.Series:
    """1-D Kalman filter (random-walk state) over closes."""
    z = c.to_numpy(dtype=float)
    n = len(z)
    out = np.full(n, np.nan)
    if n == 0:
        return pd.Series(out, index=c.index, name="kalman")
    x = z[0]
    p = p0
    for i in range(n):
        # Predict (random walk: state unchanged, variance grows).
        p_pred = p + q
        # Update with the observation.
        k = p_pred / (p_pred + r)
        x = x + k * (z[i] - x)
        p = (1.0 - k) * p_pred
        out[i] = x
    return pd.Series(out, index=c.index, name="kalman")


def add_indicators(df: pd.DataFrame, q: float = Q, r: float = R,
                   sma_n: int = SMA_N) -> pd.DataFrame:
    df = df.copy()
    df["kalman"] = kalman_filter(df["c"], q=q, r=r)
    df["kalman_sma"] = B.sma(df["kalman"], sma_n)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
