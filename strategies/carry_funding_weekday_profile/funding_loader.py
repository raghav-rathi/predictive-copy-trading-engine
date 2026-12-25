"""Funding/candle cache loader for batch-76 carry units.

Reads data/funding/{COIN}_1h.csv and data/candles/{COIN}_1h.csv
(local caches, git-ignored), binds to the batch-76 window,
returns hour-open ms + hourly funding rate / close arrays.
Paper only, no network.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"
CANDLE_DIR = REPO_ROOT / "data" / "candles"
START_MS = 1773525600000   # 2026-03-14T22:00:00Z
END_MS = 1798207200000     # 2026-12-25T14:00:00Z (exclusive)


def load_funding(coin: str, funding_dir=FUNDING_DIR,
                 start_ms: int = START_MS, end_ms: int = END_MS):
    """(t_ms int64 array, hourly rate array) inside the window."""
    path = Path(funding_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path).drop_duplicates("t").sort_values("t")
    m = (df["t"] >= start_ms) & (df["t"] < end_ms)
    df = df[m]
    return df["t"].to_numpy(np.int64), df["funding_rate"].to_numpy(float)


def load_aligned(coins, funding_dir=None):
    """(t_ms, rates[n_hours, n_coins]) on the common timestamps."""
    series = {}
    for coin in coins:
        t, r = (load_funding(coin, funding_dir) if funding_dir
                else load_funding(coin))
        series[coin] = dict(zip(t.tolist(), r.tolist()))
    common = sorted(set.intersection(*(set(s) for s in series.values())))
    t = np.asarray(common, dtype=np.int64)
    rates = np.column_stack([[series[c][int(x)] for x in common]
                             for c in coins])
    return t, rates


def load_closes(coin: str = "BTC", candle_dir=CANDLE_DIR,
                start_ms: int = START_MS, end_ms: int = END_MS):
    """(t_ms int64 array, hourly close array) inside the window."""
    path = Path(candle_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path).drop_duplicates("t").sort_values("t")
    m = (df["t"] >= start_ms) & (df["t"] < end_ms)
    df = df[m]
    return df["t"].to_numpy(np.int64), df["c"].to_numpy(float)
