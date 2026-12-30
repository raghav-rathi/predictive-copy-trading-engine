"""Funding cache loader (batch 81). Reads data/funding/{COIN}_1h.csv
(local cache, git-ignored), binds to the batch-81 window. Paper only."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
from strategies.carry_leave_one_coin_out import risk as R
REPO_ROOT = Path(__file__).resolve().parents[2]
FUNDING_DIR = REPO_ROOT / "data" / "funding"

def load_aligned(coins, funding_dir=None):
    series = {}
    for coin in coins:
        path = Path(funding_dir or FUNDING_DIR) / f"{coin}_1h.csv"
        df = pd.read_csv(path).drop_duplicates("t").sort_values("t")
        df = df[(df["t"] >= R.START_MS) & (df["t"] < R.END_MS)]
        series[coin] = dict(zip(df["t"].tolist(), df["funding_rate"].tolist()))
    common = sorted(set.intersection(*(set(s) for s in series.values())))
    t = np.asarray(common, dtype=np.int64)
    rates = np.column_stack([[series[c][int(x)] for x in common] for c in coins])
    return t, rates
