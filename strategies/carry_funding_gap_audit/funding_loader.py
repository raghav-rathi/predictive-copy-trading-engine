"""Funding cache loader for batch-77 carry units.

Reads data/funding/{COIN}_1h.csv (local cache, git-ignored),
binds to the batch-77 window. load_funding_raw preserves
every row exactly as stored (the gap audit must see
duplicates/misalignment, not have them cleaned away);
load_funding/load_aligned dedupe+sort as in batch 76.
Paper only, no network.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"
START_MS = 1773525600000   # 2026-03-14T22:00:00Z
END_MS = 1798293600000     # 2026-12-26T14:00:00Z (exclusive)


def load_funding_raw(coin: str, funding_dir=FUNDING_DIR,
                     start_ms: int = START_MS, end_ms: int = END_MS):
    """(t_ms, rate) for every stored row in the window,
    in file order — duplicates and misalignment preserved."""
    path = Path(funding_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path)
    m = (df["t"] >= start_ms) & (df["t"] < end_ms)
    df = df[m]
    return df["t"].to_numpy(np.int64), df["funding_rate"].to_numpy(float)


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
