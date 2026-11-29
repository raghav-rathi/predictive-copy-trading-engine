"""Yang-Zhang realized-volatility indicators (Yang & Zhang 2000).

    yz_term_overnight -- per-bar overnight variance term:
                        ln(O[i] / C[i-1])^2, clipped at >= 0.
    yz_term_oc       -- per-bar open-to-close variance term:
                        ln(C[i] / O[i])^2, clipped at >= 0.
    yz_term_rs       -- per-bar Rogers-Satchell variance term:
                        ln(H[i]/C[i]) * ln(H[i]/O[i])
                        + ln(L[i]/C[i]) * ln(L[i]/O[i]),
                        clipped at >= 0.
    yz_var           -- Yang-Zhang variance: rolling 20-bar mean
                        of the overnight term
                        + k * (rolling 20-bar mean of the
                        open-to-close term)
                        + (1 - k) * (rolling 20-bar mean of the
                        Rogers-Satchell term),
                        with k = 0.34 / (1.34 + (n+1)/(n-1)),
                        n = 20 (k = 0.13904433921653034),
                        clipped at >= 0 before the square root.
    yz_vol           -- sqrt(yz_var): the realized-volatility
                        estimate. NOT annualized -- the GK /
                        Parkinson siblings in this repo use the
                        raw per-bar vol scale, and the SMA
                        comparison must stay apples-to-apples.
    yz_vol_sma       -- SMA(yz_vol, 60): the slow volatility
                        baseline the expansion is measured against.
    ema20            -- EMA(close, 20): trend direction filter.
    atr14            -- Wilder ATR(14) for risk.

No lookahead: every column is a causal rolling/EWMA
function of bars up to and including the current one.
The overnight term uses only the previous bar's close,
which is known by bar i.
"""

import numpy as np
import pandas as pd

from strategies import base as B

VOL_WINDOW = 20
VOL_SMA = 60
EMA_N = 20
ATR_N = 14
N = VOL_WINDOW


def yang_zhang_k(n: int = N) -> float:
    """Yang-Zhang weighting constant for window n.

    k = 0.34 / (1.34 + (n+1)/(n-1)); for n = 20,
    k = 0.34 / (1.34 + 21/19) = 0.13904433921653034.
    """
    return 0.34 / (1.34 + (n + 1) / (n - 1))


YZ_K = yang_zhang_k(N)


def add_indicators(
    df: pd.DataFrame,
    vol_window: int = VOL_WINDOW,
    vol_sma: int = VOL_SMA,
    ema_n: int = EMA_N,
    atr_n: int = ATR_N,
) -> pd.DataFrame:
    df = df.copy()
    k = yang_zhang_k(vol_window)
    prev_c = df["c"].shift(1)
    # Per-bar variance terms, each clipped at zero BEFORE averaging
    # (same convention as the Garman-Klass build in this repo).
    overnight = np.log(df["o"] / prev_c) ** 2
    overnight = overnight.clip(lower=0.0)
    oc = np.log(df["c"] / df["o"]) ** 2
    oc = oc.clip(lower=0.0)
    rs = (
        np.log(df["h"] / df["c"]) * np.log(df["h"] / df["o"])
        + np.log(df["l"] / df["c"]) * np.log(df["l"] / df["o"])
    )
    rs = rs.clip(lower=0.0)
    df["yz_term_overnight"] = overnight
    df["yz_term_oc"] = oc
    df["yz_term_rs"] = rs
    var = (
        overnight.rolling(vol_window, min_periods=vol_window).mean()
        + k * oc.rolling(vol_window, min_periods=vol_window).mean()
        + (1 - k) * rs.rolling(vol_window, min_periods=vol_window).mean()
    )
    var = var.clip(lower=0.0)
    df["yz_var"] = var
    df["yz_vol"] = np.sqrt(var)
    df["yz_vol_sma"] = B.sma(df["yz_vol"], vol_sma)
    df["ema20"] = B.ema(df["c"], ema_n)
    df["atr14"] = B.atr(df["h"], df["l"], df["c"], atr_n)
    return df
