"""MESA Adaptive Moving Average + FAMA (John Ehlers, 2001).

Ehlers, "MESA Adaptive Moving Averages", Technical Analysis of
Stocks & Commodities, Sep 2001 (and Rocket Science for Traders).
Implemented from Ehlers' published EasyLanguage recurrence
(TA-Lib MAMA logic), pure numpy — no TA-Lib import.

Input price is the median price P = (H+L)/2, Ehlers' default.

Per bar (all lags are previously computed values, zero before
bar 0):

    Smooth    = (4*P + 3*P[1] + 2*P[2] + P[3]) / 10
    scale     = 0.075*Period[1] + 0.54
    Detrender = (0.0962*Smooth + 0.5769*Smooth[2]
                 - 0.5769*Smooth[4] - 0.0962*Smooth[6]) * scale
    Q1        = Hilbert transform of Detrender (same taps) * scale
    I1        = Detrender[3]
    jI, jQ    = Hilbert transforms of I1 and Q1 (same taps) * scale
    I2        = I1 - jQ,  Q2 = Q1 + jI, each smoothed 0.2/0.8
    Re, Im    = homodyne discriminator of (I2, Q2), smoothed 0.2/0.8
    Period    = 360 / atan(Im/Re) in degrees when Im, Re != 0,
                rate-limited to [0.67x, 1.5x] of Period[1],
                clamped to [6, 50], smoothed 0.2/0.8
    Phase     = atan2(Q2, I2) in degrees (kept when I2 == 0)
    DeltaPhase = Phase[1] - Phase, floored at 1 degree
    Alpha     = clamp(FastLimit / DeltaPhase, SlowLimit, FastLimit)
    MAMA      = Alpha*P + (1-Alpha)*MAMA[1]
    FAMA      = 0.5*Alpha*MAMA + (1-0.5*Alpha)*FAMA[1]

All angles are in degrees, following Ehlers' EasyLanguage
(TradeStation ArcTangent returns degrees). The homodyne period
only feeds the detrender scale factor; Alpha comes from the
phase advance.

Columns: mama, fama, alpha, phase, delta_phase, period,
smooth_period, atr (Wilder ATR(14) for the risk layer).

No lookahead: every value on bar i uses prices through bar i
only. MAMA/FAMA are defined from bar 0 (zero-initialised
recurrences); WARMUP is 120 for margin.
"""

import numpy as np
import pandas as pd

from strategies import base as B

FAST_LIMIT = 0.5
SLOW_LIMIT = 0.05


def add_indicators(df: pd.DataFrame, fast_limit: float = FAST_LIMIT,
                   slow_limit: float = SLOW_LIMIT) -> pd.DataFrame:
    df = df.copy()
    p = ((df["h"] + df["l"]) / 2).to_numpy(dtype=float)
    n = len(df)

    smooth = np.zeros(n)
    detr = np.zeros(n)
    q1 = np.zeros(n)
    i1 = np.zeros(n)
    ji = np.zeros(n)
    jq = np.zeros(n)
    i2 = np.zeros(n)
    q2 = np.zeros(n)
    re_ = np.zeros(n)
    im_ = np.zeros(n)
    period = np.zeros(n)
    speriod = np.zeros(n)
    phase = np.zeros(n)
    dphase = np.zeros(n)
    alpha = np.zeros(n)
    mama = np.zeros(n)
    fama = np.zeros(n)

    for i in range(n):
        def lag(arr, k):
            return arr[i - k] if i - k >= 0 else 0.0

        smooth[i] = (4 * p[i] + 3 * lag(p, 1) + 2 * lag(p, 2) + lag(p, 3)) / 10
        scale = 0.075 * lag(period, 1) + 0.54
        detr[i] = (0.0962 * smooth[i] + 0.5769 * lag(smooth, 2)
                   - 0.5769 * lag(smooth, 4) - 0.0962 * lag(smooth, 6)) * scale
        q1[i] = (0.0962 * detr[i] + 0.5769 * lag(detr, 2)
                 - 0.5769 * lag(detr, 4) - 0.0962 * lag(detr, 6)) * scale
        i1[i] = lag(detr, 3)
        ji[i] = (0.0962 * i1[i] + 0.5769 * lag(i1, 2)
                 - 0.5769 * lag(i1, 4) - 0.0962 * lag(i1, 6)) * scale
        jq[i] = (0.0962 * q1[i] + 0.5769 * lag(q1, 2)
                 - 0.5769 * lag(q1, 4) - 0.0962 * lag(q1, 6)) * scale
        i2_raw = i1[i] - jq[i]
        q2_raw = q1[i] + ji[i]
        i2[i] = 0.2 * i2_raw + 0.8 * lag(i2, 1)
        q2[i] = 0.2 * q2_raw + 0.8 * lag(q2, 1)
        re_raw = i2[i] * lag(i2, 1) + q2[i] * lag(q2, 1)
        im_raw = i2[i] * lag(q2, 1) - q2[i] * lag(i2, 1)
        re_[i] = 0.2 * re_raw + 0.8 * lag(re_, 1)
        im_[i] = 0.2 * im_raw + 0.8 * lag(im_, 1)

        per = lag(period, 1)
        if im_[i] != 0.0 and re_[i] != 0.0:
            per = 360.0 / np.degrees(np.arctan(im_[i] / re_[i]))
            if per > 1.5 * lag(period, 1):
                per = 1.5 * lag(period, 1)
            if per < 0.67 * lag(period, 1):
                per = 0.67 * lag(period, 1)
            if per < 6.0:
                per = 6.0
            if per > 50.0:
                per = 50.0
            per = 0.2 * per + 0.8 * lag(period, 1)
        period[i] = per
        speriod[i] = 0.33 * per + 0.67 * lag(speriod, 1)

        if i2[i] != 0.0:
            phase[i] = np.degrees(np.arctan2(q2[i], i2[i]))
        else:
            phase[i] = lag(phase, 1)
        dp = lag(phase, 1) - phase[i]
        if dp < 1.0:
            dp = 1.0
        dphase[i] = dp

        al = fast_limit / dp
        if al < slow_limit:
            al = slow_limit
        if al > fast_limit:
            al = fast_limit
        alpha[i] = al

        mama[i] = al * p[i] + (1.0 - al) * lag(mama, 1)
        fama[i] = 0.5 * al * mama[i] + (1.0 - 0.5 * al) * lag(fama, 1)

    df["mama"] = mama
    df["fama"] = fama
    df["alpha"] = alpha
    df["phase"] = phase
    df["delta_phase"] = dphase
    df["period"] = period
    df["smooth_period"] = speriod
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
