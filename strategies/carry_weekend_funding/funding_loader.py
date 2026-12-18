"""Funding-cache loader shared by batch-69 carry units.

Reads data/funding/{COIN}_1h.csv (local cache, git-ignored),
binds to the batch-69 window, returns hour-open ms + hourly
funding rate arrays. Paper only, no network.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"
START_MS = 1773525600000   # 2026-03-14T22:00:00Z
END_MS = 1797602400000     # 2026-12-18T14:00:00Z (exclusive)


def load_funding(coin: str, funding_dir=FUNDING_DIR,
                 start_ms: int = START_MS, end_ms: int = END_MS):
    """(t_ms int64 array, hourly rate array) inside the window."""
    path = Path(funding_dir) / f"{coin}_1h.csv"
    df = pd.read_csv(path).drop_duplicates("t").sort_values("t")
    m = (df["t"] >= start_ms) & (df["t"] < end_ms)
    df = df[m]
    return df["t"].to_numpy(np.int64), df["funding_rate"].to_numpy(float)
