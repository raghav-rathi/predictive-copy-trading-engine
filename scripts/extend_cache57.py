#!/usr/bin/env python3
"""Extend the local 1h candle cache to the batch-57 window end.

Fetches Hyperliquid candleSnapshot bars for the gap between the
current cache binding (2026-12-05 13:00 UTC, t=1796475600000) and
the batch-57 window end (2026-12-06 14:00 UTC exclusive,
END_MS=1796565600000, last bar 13:00 UTC) in 1-day chunks per
coin, with retries/backoff on 429 / RemoteDisconnected (batch 48
needed 1-day chunks for ETH/HYPE). Appends only bars newer than
the cached max t, dedups, sorts, and rewrites the CSVs.

Paper only. Run from the repo root:
    python3 scripts/extend_cache57.py

The CSVs under data/candles/ are LOCAL ONLY (git-ignored cache) —
this script never commits them.
"""

import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pandas as pd

INFO_URL = "https://api.hyperliquid.xyz/info"
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "candles")
COINS = ["BTC", "ETH", "HYPE"]
END_MS = 1796565600000    # batch-57 window end (2026-12-06 14:00 UTC, exclusive)
CHUNK_MS = 86_400_000     # 1-day chunks


def _fetch_window(coin: str, start_ms: int, end_ms: int) -> list:
    payload = {
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": "1h", "startTime": start_ms, "endTime": end_ms},
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        INFO_URL, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        out = json.loads(resp.read().decode())
    return out if isinstance(out, list) else []


def extend_coin(coin: str) -> int:
    path = os.path.join(CACHE_DIR, f"{coin}_1h.csv")
    df = pd.read_csv(path)
    last_t = int(df["t"].max())
    print(f"{coin}: cached {len(df)} bars, last t={last_t}", flush=True)
    rows: list[dict] = []
    cur = last_t + 3_600_000
    while cur < END_MS:
        nxt = min(cur + CHUNK_MS, END_MS)
        for attempt in range(40):
            try:
                rows.extend(_fetch_window(coin, cur, nxt))
                break
            except Exception as exc:  # 429 / RemoteDisconnected / IncompleteRead
                if attempt == 39:
                    raise RuntimeError(
                        f"candle fetch failed for {coin} {cur}-{nxt} after retries: {exc}"
                    )
                time.sleep(min(2.0 * (attempt + 1), 15.0))
        cur = nxt
        time.sleep(0.5)
    new = pd.DataFrame(
        [
            {
                "t": int(r["t"]),
                "o": float(r["o"]),
                "h": float(r["h"]),
                "l": float(r["l"]),
                "c": float(r["c"]),
                "v": float(r["v"]),
            }
            for r in rows
        ]
    )
    if len(new):
        # The API may return the bar starting exactly at END_MS (the
        # still-forming current-hour bar); the window end is exclusive,
        # so drop it — the cache binds at the last fully closed bar.
        new = new[(new["t"] > last_t) & (new["t"] < END_MS)]
        df = pd.concat([df, new], ignore_index=True)
        df = df.drop_duplicates(subset="t").sort_values("t").reset_index(drop=True)
        df.to_csv(path, index=False)
    print(f"{coin}: +{len(new)} bars, now {len(df)} bars, last t={int(df['t'].max())}", flush=True)
    return len(new)


def main() -> int:
    total = 0
    for coin in COINS:
        total += extend_coin(coin)
    print(f"TOTAL new bars: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
