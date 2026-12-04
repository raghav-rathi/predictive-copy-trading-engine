"""Delta-neutral funding farm indicators.

Merges the per-coin hourly funding rates from the local cache
(data/funding/{COIN}_1h.csv, columns t,funding_rate, populated by
strategies/funding_fade/fetch_funding.py from Hyperliquid
fundingHistory) onto the candle frame on t, and computes the 7-day
(168h) rolling mean funding rate per coin.

SIGN CONVENTION (verified against strategies/funding_fade and
strategies/backtest.py funding_pnl_usd): funding_rate > 0 means
LONGS pay SHORTS, so a SHORT perp EARNS +rate per hour and a LONG
perp PAYS it. The farm holds short perp + long spot, so its hourly
funding PnL is +notional x funding_rate of the held coin.

Causality note: the 168h rolling mean is computed on the FULL
funding cache (which starts ~220h before the backtest window)
BEFORE merging onto the candle frame, so the 7d average is valid
from the first candle bar and still uses only funding rows with
t <= the bar's t. No lookahead.

Columns:

    fund_<COIN>      -- hourly funding rate for the coin
    fund_7d_<COIN>   -- 168h rolling mean funding rate
    fund_7d_top      -- max of the three 7d averages
    funding_rank     -- coin with the highest 7d average

If the cache file is missing, or any bar in the window has no
funding row, a clear ValueError is raised — the series is NEVER
silently replaced with another coin's series or with zeros.

Test path: add_indicators(df, funding_dfs={<COIN>: DataFrame with
t and funding_rate}) bypasses the cache files entirely, so unit
tests stay network-free and file-free.
"""

import os

import numpy as np
import pandas as pd

from strategies.delta_neutral_funding_farm.risk import AVG_HOURS

COINS = ("BTC", "ETH", "HYPE")

_CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "funding")


def _load_funding_csv(coin: str) -> pd.DataFrame:
    path = os.path.join(_CACHE_DIR, f"{coin}_1h.csv")
    if not os.path.exists(path):
        raise ValueError(
            f"delta_neutral_funding_farm: no funding cache for coin {coin!r} "
            f"at {path}. Run `python3 strategies/funding_fade/fetch_funding.py "
            f"{coin}` to populate data/funding/ (local cache, not committed)."
        )
    return pd.read_csv(path)


def add_indicators(
    df: pd.DataFrame,
    funding_dfs: dict[str, pd.DataFrame] | None = None,
) -> pd.DataFrame:
    df = df.copy()
    for coin in COINS:
        if funding_dfs is not None:
            f = funding_dfs[coin][["t", "funding_rate"]].copy()
        else:
            f = _load_funding_csv(coin)
        f["t"] = f["t"].astype("int64")
        f = f.drop_duplicates(subset="t", keep="first").sort_values("t")
        # Rolling mean on the FULL funding history first, so the 7d
        # average is valid from the first candle bar (causal: only
        # rows with t <= the bar's t enter its mean).
        f[f"fund_7d_{coin}"] = f["funding_rate"].rolling(
            AVG_HOURS, min_periods=AVG_HOURS
        ).mean()
        f = f.rename(columns={"funding_rate": f"fund_{coin}"})
        df = df.merge(
            f[["t", f"fund_{coin}", f"fund_7d_{coin}"]], on="t", how="left"
        )
    avg_cols = [f"fund_7d_{c}" for c in COINS]
    raw_cols = [f"fund_{c}" for c in COINS]
    # Only the RAW funding rate is checked for gaps: the 168h mean
    # is legitimately NaN for its first 167 bars when the funding
    # history starts at the grid start (the real cache starts ~220h
    # before the window, so the mean is valid from bar 0 there).
    missing = df[raw_cols].isna()
    if missing.any().any():
        bad = missing.any(axis=1)
        first = df.loc[bad, "t"].iloc[0]
        n_missing = int(bad.sum())
        raise ValueError(
            "delta_neutral_funding_farm: "
            f"{n_missing} bars have no funding row (first missing t={first}). "
            "Re-run fetch_funding.py to refresh data/funding/; "
            "never fill missing funding with zeros."
        )
    df["fund_7d_top"] = df[avg_cols].max(axis=1)
    # Rank by numpy argmax (NaN -> -inf) instead of idxmax: idxmax
    # warns/errors on all-NaN rows, and the first 167 bars can be
    # all-NaN when the funding history starts at the grid start.
    # Signals skip those rows via the NaN fund_7d_top anyway.
    vals = df[avg_cols].to_numpy(dtype=float)
    rank_idx = np.argmax(np.where(np.isnan(vals), -np.inf, vals), axis=1)
    df["funding_rank"] = [COINS[i] for i in rank_idx]
    return df
