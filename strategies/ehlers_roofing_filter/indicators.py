"""Roofing Filter (John Ehlers).

Ehlers, Cycle Analytics for Traders (2013), ch. 7, and
"Predictive Indicators" Code Listing 2. A two-pole high-pass
filter (48-bar cutoff) removes slow drift, and a SuperSmoother
(10-bar) removes high-frequency noise — the combination is a
bandpass "roofing filter" that isolates the cyclic component
of price.

Input price is P = (H+L)/2.

    alpha1 = (cos(0.707*360/48) + sin(0.707*360/48) - 1)
             / cos(0.707*360/48)          [angles in degrees]
    HP_t   = (1 - alpha1/2)^2 * (P_t - 2*P[t-1] + P[t-2])
             + 2*(1 - alpha1)*HP[t-1] - (1 - alpha1)^2*HP[t-2]
    a1     = exp(-1.414*pi/10)
    b1     = 2*a1*cos(1.414*180/10)       [degrees]
    c2     = b1,  c3 = -a1^2,  c1 = 1 - c2 - c3
    Roof_t = c1*(HP_t + HP[t-1])/2 + c2*Roof[t-1] + c3*Roof[t-2]

The 0.707 factor belongs to the two-pole form of the high-pass
(the single-pole form omits it); it is used here as specified.

Columns: hp (high-pass output), roof (roofing filter),
atr (Wilder ATR(14) for the risk layer).

No lookahead: every value on bar i uses prices through bar i
only. HP/Roof are defined from bar 0 (zero-initialised
recurrences, missing price lags filled with the first price);
WARMUP is 120 for margin.
"""

import math

import numpy as np
import pandas as pd

from strategies import base as B

HP_PERIOD = 48
SS_PERIOD = 10


def _hp_alpha(period: int = HP_PERIOD) -> float:
    ang = 0.707 * 360.0 / period
    cos_a = math.cos(math.radians(ang))
    sin_a = math.sin(math.radians(ang))
    return (cos_a + sin_a - 1.0) / cos_a


def _ss_coeffs(period: int = SS_PERIOD):
    a1 = math.exp(-1.414 * math.pi / period)
    b1 = 2 * a1 * math.cos(math.radians(1.414 * 180.0 / period))
    c2 = b1
    c3 = -a1 * a1
    c1 = 1.0 - c2 - c3
    return c1, c2, c3


def add_indicators(df: pd.DataFrame, hp_period: int = HP_PERIOD,
                   ss_period: int = SS_PERIOD) -> pd.DataFrame:
    df = df.copy()
    p = ((df["h"] + df["l"]) / 2).to_numpy(dtype=float)
    n = len(df)

    alpha1 = _hp_alpha(hp_period)
    c1, c2, c3 = _ss_coeffs(ss_period)
    k0 = (1.0 - alpha1 / 2.0) ** 2
    k1 = 2.0 * (1.0 - alpha1)
    k2 = (1.0 - alpha1) ** 2

    hp = np.zeros(n)
    roof = np.zeros(n)
    for i in range(n):
        p0 = p[i]
        p1 = p[i - 1] if i - 1 >= 0 else p[0]
        p2 = p[i - 2] if i - 2 >= 0 else p[0]
        hp_prev = hp[i - 1] if i - 1 >= 0 else 0.0
        hp_prev2 = hp[i - 2] if i - 2 >= 0 else 0.0
        hp[i] = (k0 * (p0 - 2 * p1 + p2)
                 + k1 * hp_prev - k2 * hp_prev2)
        roof_prev = roof[i - 1] if i - 1 >= 0 else 0.0
        roof_prev2 = roof[i - 2] if i - 2 >= 0 else 0.0
        roof[i] = (c1 * (hp[i] + hp_prev) / 2.0
                   + c2 * roof_prev + c3 * roof_prev2)

    df["hp"] = hp
    df["roof"] = roof
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
