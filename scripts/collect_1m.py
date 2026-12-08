"""Append-only 1m candle cache for BTC/ETH/HYPE (batch 59).

Batch 58's open thread: "collect 1m candles live before
re-running the markout gate". Hyperliquid's public
``candleSnapshot`` serves only the most recent ~5,000 1m
candles (~3.5 days), so a fresh checkout can never see older
1m history — unless somebody saved it while it was servable.
This script is that somebody: it appends new 1m bars for
BTC/ETH/HYPE into ``data/candles_1m/<COIN>_1m.ndjson``
(git-ignored local cache) so future batches accumulate real 1m
history day by day.

Safety (re-runnable by cron or by hand):

* deduplicates on ``T`` (bar open time, ms) — a bar already in
  the file is never written twice;
* only appends bars NEWER than the newest stored bar, and only
  bars for minutes that have fully closed (``T + 60_000 <= now``)
  — the current open minute is never stored, so a stored bar's
  close is never a half-formed value that a later run would
  have to overwrite;
* a first run (empty cache) fetches back to the retention
  limit (~5,000 bars) automatically;
* the file is opened in append mode — no rewrite, no data loss
  if the fetch fails halfway (bars already appended stay).

Run from the repo root::

    python3 scripts/collect_1m.py            # BTC, ETH, HYPE
    python3 scripts/collect_1m.py --coins BTC # one coin only

Paths are repo-relative (``Path(__file__).resolve().parents[1]``),
never a path outside the repo. Paper only: this only reads
public candles, never places orders.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

# Resolve repo root (parent of scripts/) so this works from any cwd.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from strategies.markout_scorer.fetch import fetch_candles, ms_to_iso  # noqa: E402

INTERVAL_MS = 60_000
RETENTION_CANDLES = 5_000  # endpoint serves ~5,000 1m bars per request
COINS = ("BTC", "ETH", "HYPE")


def cache_dir() -> str:
    """``<repo>/data/candles_1m`` (git-ignored; see .gitignore)."""
    return os.path.join(_REPO_ROOT, "data", "candles_1m")


def cache_path(coin: str) -> str:
    return os.path.join(cache_dir(), f"{coin}_1m.ndjson")


def load_cached(coin: str) -> dict:
    """Stored bars as {T_ms: bar dict}, sorted by T. Missing or
    corrupt lines are skipped (recorded in the returned dict's
    caller-visible count only — the file is append-only here,
    never rewritten)."""
    path = cache_path(coin)
    bars: dict[int, dict] = {}
    if not os.path.exists(path):
        return bars
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                bar = json.loads(line)
                t = int(float(bar.get("T", 0) or 0))
                if t > 0:
                    bars[t] = bar
            except (ValueError, TypeError, AttributeError):
                continue
    return dict(sorted(bars.items()))


def append_candles(coin: str, bars: list) -> int:
    """Append bars newer than the newest stored bar (dedup on T,
    complete minutes only). Returns the number appended. Creates
    the cache dir on first use. ``bars`` are normalized dicts
    with T/o/h/l/c (see ``fetch_candles``)."""
    stored = load_cached(coin)
    newest = max(stored) if stored else 0
    now = int(time.time() * 1000)
    fresh = []
    seen = set(stored)
    for bar in sorted(bars, key=lambda b: b["T"]):
        t = bar["T"]
        if t <= newest or t in seen:
            continue
        if t + INTERVAL_MS > now:
            continue  # current open minute — not closed yet
        fresh.append(bar)
        seen.add(t)
    if not fresh:
        return 0
    os.makedirs(cache_dir(), exist_ok=True)
    with open(cache_path(coin), "a") as fh:
        for bar in fresh:
            fh.write(json.dumps(bar, sort_keys=True) + "\n")
    return len(fresh)


def collect(coin: str, now_ms: int | None = None) -> dict:
    """Fetch the 1m bars missing from ``coin``'s cache and append
    them. Returns {"coin", "cached_before", "fetched", "appended",
    "cached_after", "oldest_ms", "newest_ms", "fetch_start_iso"}.
    On an empty cache the fetch reaches back to the retention
    limit (the endpoint caps at ~5,000 bars); afterwards it
    fetches only from the newest stored bar."""
    now = now_ms if now_ms is not None else int(time.time() * 1000)
    stored = load_cached(coin)
    cached_before = len(stored)
    if stored:
        fetch_start = max(stored) + INTERVAL_MS
    else:
        fetch_start = now - RETENTION_CANDLES * INTERVAL_MS
    bars = fetch_candles(coin, fetch_start, now, interval="1m")
    appended = append_candles(coin, bars)
    after = load_cached(coin)
    return {
        "coin": coin,
        "cached_before": cached_before,
        "fetched": len(bars),
        "appended": appended,
        "cached_after": len(after),
        "oldest_ms": min(after) if after else None,
        "oldest_iso": ms_to_iso(min(after)) if after else None,
        "newest_ms": max(after) if after else None,
        "newest_iso": ms_to_iso(max(after)) if after else None,
        "fetch_start_iso": ms_to_iso(fetch_start),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coins", nargs="+", default=list(COINS),
                        help="coins to collect (default: BTC ETH HYPE)")
    args = parser.parse_args(argv)
    for coin in args.coins:
        res = collect(coin)
        print(f"{coin}: cached {res['cached_before']} -> "
              f"{res['cached_after']} (+{res['appended']} appended, "
              f"{res['fetched']} fetched); range "
              f"{res['oldest_iso']} -> {res['newest_iso']}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
