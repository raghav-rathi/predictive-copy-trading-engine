"""Hurst exponent regime filter indicators.

Rolling 100-bar Hurst exponent by rescaled-range (R/S)
analysis on log returns: for a window of 100 log returns,
demean, take the cumulative sum, R = max - min of that
cumulative-deviation range, S = sample standard deviation of
the returns, and H = log(R/S) / log(100/2). H ~ 0.5 is a
random walk, H > 0.5 trending/persistent, H < 0.5
mean-reverting/anti-persistent.

Regimes (fixed a priori):

    trend regime        H > 0.55
    mean-reversion      H < 0.45
    dead zone           0.45 <= H <= 0.55 (no entries)

The EMAs are the trigger: EMA(12) vs EMA(26). In the trend
regime the cross is traded in its own direction; in the
mean-reversion regime the cross is faded.

Columns:

    hurst      -- rolling 100-bar Hurst exponent (NaN until 101 closes)
    trend_regime -- hurst > 0.55
    mr_regime    -- hurst < 0.45
    ema_fast   -- EMA(12)
    ema_slow   -- EMA(26)
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses closes through bar i
only. Known caveat, disclosed not tuned away: the R/S
estimator is upward-biased in small samples (a pure random
walk reads ~0.6 at n=100), so the trend regime fires more
often than the mean-reversion regime on noise; the thresholds
were fixed a priori anyway.
"""

import numpy as np
import pandas as pd

from strategies import base as B

HURST_WINDOW = 100  # log returns per Hurst window (101 closes)
EMA_FAST = 12
EMA_SLOW = 26
HURST_HI = 0.55
HURST_LO = 0.45


def _hurst_rs(log_closes: np.ndarray) -> float:
    """R/S Hurst estimate from a window of log closes."""
    rets = np.diff(log_closes)
    n = len(rets)
    if n < 2:
        return np.nan
    rets = rets - rets.mean()
    cs = np.cumsum(rets)
    r = cs.max() - cs.min()
    s = rets.std(ddof=1)
    if s <= 0 or r <= 0:
        return np.nan
    return float(np.log(r / s) / np.log(n / 2.0))


def hurst_series(c: pd.Series, window: int = HURST_WINDOW) -> pd.Series:
    """Rolling Hurst exponent; first valid value at bar ``window``."""
    log_c = np.log(c.astype(float))
    return log_c.rolling(window + 1, min_periods=window + 1).apply(
        _hurst_rs, raw=True
    )


def add_indicators(df: pd.DataFrame, window: int = HURST_WINDOW,
                   fast: int = EMA_FAST, slow: int = EMA_SLOW,
                   hi: float = HURST_HI, lo: float = HURST_LO) -> pd.DataFrame:
    df = df.copy()
    df["hurst"] = hurst_series(df["c"], window=window)
    df["trend_regime"] = (df["hurst"] > hi).fillna(False).astype(bool)
    df["mr_regime"] = (df["hurst"] < lo).fillna(False).astype(bool)
    df["ema_fast"] = B.ema(df["c"], fast)
    df["ema_slow"] = B.ema(df["c"], slow)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
