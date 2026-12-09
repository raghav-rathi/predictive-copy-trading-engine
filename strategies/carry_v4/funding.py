"""Funding data for carry_v4 (batch 60, ledger experiment #1).

Two sources, both hourly and hour-aligned:

* BTC / ETH / HYPE: the repo's local funding cache,
  ``data/funding/{COIN}_1h.csv`` (columns ``t,funding_rate``), read
  repo-relative via :func:`load_local_funding`. The cache already
  reaches 2026-12-09 13:00 UTC (last t = 1796821200000).
* SOL: there is NO local funding cache for SOL, so
  :func:`fetch_sol_funding` pulls it live from the Hyperliquid
  ``fundingHistory`` endpoint in 1-day chunks (the endpoint caps
  responses at ~500 rows, and 1-day chunks are the robust choice
  on this VM — see ``FETCH_CHUNK_MS``) and caches it to
  ``strategies/carry_v4/sol_funding_1h.csv``. Funding timestamps
  arrive a few tens of ms past the hour and are floored to the
  hour-open ms, exactly as the existing fetcher does.

Live HTTP lives ONLY in this module's fetch functions (called by
``run_backtest.py``, never by the tests). :func:`build_frame`
merges the four coins onto one hourly grid and adds the trailing
30-day (720h) mean funding and positive/negative share columns
the trigger reads.
"""

import json
import os
import time
import urllib.request

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH", "HYPE", "SOL")

HYPERLIQUID_INFO_URL = "https://api.hyperliquid.xyz/info"

# fundingHistory caps responses at ~500 rows: 10-day (240h) chunks
# stay under the cap, but urllib intermittently drops larger
# responses mid-read on this VM (IncompleteRead on the 10-day SOL
# chunk, 2026-12-09), while 1-day chunks fetch cleanly. 1-day
# chunks cost ~2 minutes of polite pacing for the full SOL range
# and are the robust choice here.
FETCH_CHUNK_MS = 1 * 24 * 3600 * 1000
FETCH_SLEEP_S = 0.2

# SOL fetch window: 30 days of warmup before the 90-day backtest
# window (Sep 10 -> Dec 9) so the trailing-30d trigger is defined
# from the first backtest bar, plus one extra day of margin so the
# warmup start (Sep 10 minus 720h = Aug 11 14:00 UTC) is covered.
# Verified with `date -d` (UTC): 2026-08-10 14:00 = 1786370400,
# 2026-09-10 14:00 = 1789048800, 2026-12-09 14:00 = 1796824800.
SOL_FETCH_START_MS = 1786370400000  # 2026-08-10 14:00 UTC
SOL_FETCH_END_MS = 1796824800000    # 2026-12-09 14:00 UTC (exclusive)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
SOL_CACHE_PATH = os.path.join(PACKAGE_DIR, "sol_funding_1h.csv")


def fetch_funding_history(coin: str, start_ms: int, end_ms: int,
                          sleep_s: float = FETCH_SLEEP_S) -> list:
    """Raw ``fundingHistory`` rows for ``coin`` over [start_ms, end_ms).

    1-day chunks, floored to hour-open ms, deduplicated (first row
    wins), sorted ascending. Returns [(t_ms, funding_rate)].

    Transport is curl, not urllib: urllib intermittently drops
    responses from this endpoint mid-read on this VM
    (IncompleteRead on 10-day chunks, RemoteDisconnected on 1-day
    chunks, 2026-12-09) while curl fetches the same ranges
    cleanly. Each chunk is retried up to 3 times with backoff.
    """
    import subprocess

    out: dict[int, float] = {}
    cur = start_ms
    while cur < end_ms:
        chunk_end = min(cur + FETCH_CHUNK_MS, end_ms)
        payload = json.dumps(
            {"type": "fundingHistory", "coin": coin,
             "startTime": cur, "endTime": chunk_end})
        rows = None
        last_exc = None
        for attempt in range(3):
            try:
                proc = subprocess.run(
                    ["curl", "-s", "-m", "30", "-X", "POST",
                     HYPERLIQUID_INFO_URL,
                     "-H", "Content-Type: application/json",
                     "-d", payload],
                    capture_output=True, text=True, timeout=45)
                if proc.returncode != 0:
                    raise RuntimeError(
                        f"curl exited {proc.returncode}: "
                        f"{proc.stderr.strip()[:200]}")
                rows = json.loads(proc.stdout)
                if not isinstance(rows, list):
                    raise RuntimeError(
                        "unexpected fundingHistory shape: "
                        f"{str(rows)[:200]}")
                break
            except Exception as exc:  # noqa: BLE001 - retry, then raise
                last_exc = exc
                time.sleep(2.0 * (attempt + 1))
        if rows is None:
            raise RuntimeError(
                f"carry_v4: fundingHistory for {coin} "
                f"[{cur}, {chunk_end}) failed after 3 attempts: "
                f"{last_exc!r}")
        for r in rows:
            if not isinstance(r, dict):
                continue
            if "fundingRate" not in r or "time" not in r:
                continue
            t_hour = (int(r["time"]) // 3_600_000) * 3_600_000
            if t_hour not in out:
                out[t_hour] = float(r["fundingRate"])
        time.sleep(sleep_s)
        cur = chunk_end
    return sorted(out.items())


def fetch_sol_funding(start_ms: int = SOL_FETCH_START_MS,
                      end_ms: int = SOL_FETCH_END_MS,
                      cache_path: str = SOL_CACHE_PATH,
                      sleep_s: float = FETCH_SLEEP_S) -> pd.DataFrame:
    """Fetch SOL funding history and cache it to ``cache_path``.

    Returns a DataFrame with columns ``t`` (hour-open ms, int64)
    and ``funding_rate`` (float, per hour). The cache file is
    written next to this module (inside the repo) so a re-run
    reuses it instead of re-hitting the API.
    """
    pairs = fetch_funding_history("SOL", start_ms, end_ms, sleep_s=sleep_s)
    df = pd.DataFrame(pairs, columns=["t", "funding_rate"])
    df["t"] = df["t"].astype("int64")
    df = df.drop_duplicates(subset="t", keep="first").sort_values("t")
    df.to_csv(cache_path, index=False, float_format="%.10f")
    return df


def load_local_funding(coin: str) -> pd.DataFrame:
    """Load a coin's funding CSV from the repo's ``data/funding/``.

    Raises ValueError when the cache file is missing — never fills
    missing funding with zeros.
    """
    path = os.path.join(REPO_ROOT, "data", "funding", f"{coin}_1h.csv")
    if not os.path.exists(path):
        raise ValueError(
            f"carry_v4: no funding cache for coin {coin!r} at {path}. "
            "Run `python3 strategies/funding_fade/fetch_funding.py "
            f"{coin}` to populate data/funding/ (local cache).")
    df = pd.read_csv(path)
    df["t"] = df["t"].astype("int64")
    return df.drop_duplicates(subset="t", keep="first").sort_values("t")


def load_sol_funding(cache_path: str = SOL_CACHE_PATH) -> pd.DataFrame:
    """Load the cached SOL funding CSV (fetch it first if absent)."""
    if not os.path.exists(cache_path):
        return fetch_sol_funding(cache_path=cache_path)
    df = pd.read_csv(cache_path)
    df["t"] = df["t"].astype("int64")
    return df.drop_duplicates(subset="t", keep="first").sort_values("t")


def build_frame(start_ms: int, end_ms: int,
                funding_dfs: dict[str, pd.DataFrame] | None = None,
                sol_cache_path: str = SOL_CACHE_PATH) -> pd.DataFrame:
    """Hourly funding frame for all four coins over [start_ms, end_ms).

    Columns per coin: ``fund_<COIN>`` (hourly rate). The grid is the
    union of the coins' timestamps inside the window (hourly, so in
    practice a complete grid). ``funding_dfs`` injects frames (tests);
    otherwise BTC/ETH/HYPE come from the repo cache and SOL from its
    package cache (fetched live on first use). Missing funding rows
    raise — never fill with zeros.

    Warmup: the caller must pass frames that START at least 720h
    before ``start_ms`` so the trailing-30d columns are defined from
    the first window bar; the returned frame is clipped to the
    window, with the 720h rolling columns computed on the full
    (pre-window) history first.
    """
    frames = {}
    for coin in COINS:
        if funding_dfs is not None and coin in funding_dfs:
            f = funding_dfs[coin][["t", "funding_rate"]].copy()
        elif coin == "SOL":
            f = load_sol_funding(cache_path=sol_cache_path)
        else:
            f = load_local_funding(coin)
        f["t"] = f["t"].astype("int64")
        f = f.drop_duplicates(subset="t", keep="first").sort_values("t")
        f = f.rename(columns={"funding_rate": f"fund_{coin}"})
        frames[coin] = f
    grid = pd.DataFrame(
        {"t": sorted(set().union(*[set(f["t"]) for f in frames.values()]))})
    grid = grid[(grid["t"] >= start_ms) & (grid["t"] < end_ms)]
    df = grid.reset_index(drop=True)
    for coin in COINS:
        df = df.merge(frames[coin], on="t", how="left")
    raw_cols = [f"fund_{c}" for c in COINS]
    missing = df[raw_cols].isna()
    if missing.any().any():
        bad = missing.any(axis=1)
        first = df.loc[bad, "t"].iloc[0]
        raise ValueError(
            "carry_v4: "
            f"{int(bad.sum())} bars have no funding row (first missing "
            f"t={first}). Refresh data/funding/ and the SOL cache; "
            "never fill missing funding with zeros.")
    return df


def add_trigger_columns(df: pd.DataFrame,
                        window_hours: int = 720) -> pd.DataFrame:
    """Add trailing-30d (720h) mean funding and +/- share per coin.

    ``mean30d_<COIN>`` is the trailing-``window_hours`` mean hourly
    funding rate; ``pos30d_<COIN>`` / ``neg30d_<COIN>`` are the
    shares of those hours with a strictly positive / negative rate.
    Rolling means are computed on the FULL frame (which must include
    720h of warmup before the window) BEFORE any clipping, so each
    bar's stats use only funding rows with t <= the bar's t. Rows
    without a full 720h of history read NaN and never trigger.
    """
    df = df.copy()
    for coin in COINS:
        s = df[f"fund_{coin}"].astype(float)
        df[f"mean30d_{coin}"] = s.rolling(
            window_hours, min_periods=window_hours).mean()
        df[f"pos30d_{coin}"] = (
            (s > 0).astype(float).rolling(
                window_hours, min_periods=window_hours).mean())
        df[f"neg30d_{coin}"] = (
            (s < 0).astype(float).rolling(
                window_hours, min_periods=window_hours).mean())
    return df
