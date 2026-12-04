"""Volume Price Confirmation Indicator (VPCI) indicators.

Buff Dormeier's VPCI (2007 Dow Award). It asks whether volume
is confirming price: a price move that happens on rising
volume in the move's direction is confirmed; the same move
on falling volume is not.

Definitions (all causal, rolling windows end on bar i):
    VWMA(n) = sum(close * volume, n) / sum(volume, n)
    VPC     = VWMA(20) - SMA(20)          -- price confirmation
    VPR     = VWMA(5) / SMA(5)            -- short-term price ratio
    VM      = SMA(volume, 5) / SMA(volume, 20)  -- volume multiplier
    VPCI    = VPC * VPR * VM
    signal  = VWMA(VPCI, 5)               -- volume-weighted
                                              average of VPCI

VPC is the core: when recent volume-weighted price sits above
the plain 20-bar average, volume has been heavier at higher
prices (accumulation); below it, heavier at lower prices
(distribution). VPR and VM scale the signal by how strong the
short-term price/volume confirmation is; the signal line is
the volume-weighted smoothing of VPCI itself.

Columns:

    vwma_20, sma_20, vpc, vwma_5, sma_5, vpr, sma_v_5,
    sma_v_20, vm, vpci, vpci_signal
    atr -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses data through bar i
only. VWMA(20) / SMA(20) are NaN until 20 bars; the signal
line is NaN until 24 bars (VPCI needs 20, then 5 more).
"""

import pandas as pd

from strategies import base as B


def _vwma(c: pd.Series, v: pd.Series, n: int) -> pd.Series:
    pv = (c * v).rolling(n, min_periods=n).sum()
    vv = v.rolling(n, min_periods=n).sum()
    return pv / vv.replace(0, float("nan"))


def add_indicators(df: pd.DataFrame, n_long: int = 20,
                   n_short: int = 5) -> pd.DataFrame:
    df = df.copy()
    df["vwma_20"] = _vwma(df["c"], df["v"], n_long)
    df["sma_20"] = B.sma(df["c"], n_long)
    df["vpc"] = df["vwma_20"] - df["sma_20"]
    df["vwma_5"] = _vwma(df["c"], df["v"], n_short)
    df["sma_5"] = B.sma(df["c"], n_short)
    df["vpr"] = df["vwma_5"] / df["sma_5"]
    df["sma_v_5"] = B.sma(df["v"], n_short)
    df["sma_v_20"] = B.sma(df["v"], n_long)
    df["vm"] = df["sma_v_5"] / df["sma_v_20"]
    df["vpci"] = df["vpc"] * df["vpr"] * df["vm"]
    df["vpci_signal"] = _vwma(df["vpci"], df["v"], n_short)
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
