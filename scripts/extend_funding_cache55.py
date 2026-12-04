#!/usr/bin/env python3
"""Extend the local funding cache to the batch-55 window end.

Fetches Hyperliquid fundingHistory in 1-day chunks (24 rows each — the
API caps responses near ~500 rows and the endpoint intermittently
returns 429 / RemoteDisconnected, so small chunks + generous backoff
are what actually completes) and merges the new rows into
data/funding/{COIN}_1h.csv, deduplicated on the hour-open ms timestamp.

Window: from each CSV's current max t + 1h through 2026-12-04 14:00 UTC
(1796392800000, exclusive). Rows are floored to the hour open, matching
the candle grid, exactly as in strategies/funding_fade/fetch_funding.py.

Usage: python3 scripts/extend_funding_cache55.py [BTC ETH HYPE]

The CSVs under data/funding/ are LOCAL ONLY (git-ignored cache, like
data/candles/) — this script never commits them.
"""

import json
import os
import sys
import time
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "strategies", "funding_fade"))
from fetch_funding import fetch_chunk  # noqa: E402

END_MS = 1796392800000  # 2026-12-04 14:00 UTC (exclusive)
CHUNK_MS = 24 * 3_600_000  # 1 day per request
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "funding")


def extend_coin(coin: str) -> tuple[int, int, int]:
    path = os.path.join(CACHE_DIR, f"{coin}_1h.csv")
    old = pd.read_csv(path)
    start = int(old["t"].max()) + 3_600_000
    rows: dict[int, float] = {}
    cur = start
    while cur < END_MS:
        chunk_end = min(cur + CHUNK_MS, END_MS)
        fetched = None
        for attempt in range(6):
            try:
                fetched = fetch_chunk(coin, cur, chunk_end)
                break
            except Exception:
                time.sleep(15 * (attempt + 1))
        if fetched is None:
            print(f"{coin}: chunk starting {cur} failed after retries; "
                  f"stopping with {len(rows)} new rows fetched")
            break
        for r in fetched:
            if "fundingRate" in r and "time" in r:
                t_hour = (int(r["time"]) // 3_600_000) * 3_600_000
                rows.setdefault(t_hour, float(r["fundingRate"]))
        time.sleep(8)
        cur = chunk_end
    if rows:
        new = pd.DataFrame(
            [{"t": t, "funding_rate": v} for t, v in sorted(rows.items())]
        )
        merged = pd.concat([old, new], ignore_index=True)
        merged = merged.drop_duplicates(subset="t").sort_values("t")
        merged.to_csv(path, index=False)
        print(f"{coin}: +{len(new)} rows, now {len(merged)} rows, "
              f"last t={int(merged['t'].max())}", flush=True)
        return len(new), len(merged), int(merged["t"].max())
    print(f"{coin}: +0 rows, now {len(old)} rows, last t={int(old['t'].max())}",
          flush=True)
    return 0, len(old), int(old["t"].max())


def main() -> int:
    coins = sys.argv[1:] or ["BTC", "ETH", "HYPE"]
    total = 0
    for coin in coins:
        added, _, _ = extend_coin(coin)
        total += added
    print(f"TOTAL new funding rows: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
