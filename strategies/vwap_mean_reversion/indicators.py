"""Session VWAP +/-2 sigma mean-reversion indicators.

Crypto trades 24/7, so the session anchor is the UTC day
(00:00 UTC reset), not a market open. VWAP is the cumulative
typical-price x volume / cumulative volume within each UTC day,
typical price = (H+L+C)/3. Bands are VWAP +/- 2.0 * std20 of
(close - VWAP), where std20 is the rolling 20-bar (sample) std
of the close's distance from VWAP. The first bars of each UTC
day have a tiny VWAP sample — that is per spec; nothing is
smoothed across days.

Regime filter: Wilder ADX(14) from strategies.base (shared
helper — not re-implemented here).

Columns:

    vwap         -- session (UTC-day) VWAP
    vwap_band_sd -- rolling 20-bar std of (close - VWAP)
    vwap_upper   -- VWAP + 2.0 * vwap_band_sd
    vwap_lower   -- VWAP - 2.0 * vwap_band_sd
    adx          -- Wilder ADX(14)
    atr          -- Wilder ATR(14) for the risk layer

No lookahead: every value on bar i uses data through bar i only.
Bands are NaN until bar 19 (20-bar std window).
"""

import pandas as pd

from strategies import base as B

STD_WINDOW = 20
BAND_K = 2.0
ADX_N = 14


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["vwap"] = B.anchored_vwap(df["h"], df["l"], df["c"], df["v"], df["t"])
    dev = df["c"] - df["vwap"]
    df["vwap_band_sd"] = dev.rolling(STD_WINDOW, min_periods=STD_WINDOW).std()
    df["vwap_upper"] = df["vwap"] + BAND_K * df["vwap_band_sd"]
    df["vwap_lower"] = df["vwap"] - BAND_K * df["vwap_band_sd"]
    df["adx"] = B.adx(df["h"], df["l"], df["c"], ADX_N)["adx"]
    df["atr"] = B.atr(df["h"], df["l"], df["c"], 14)
    return df
