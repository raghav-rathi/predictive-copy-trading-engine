"""Local 1m candle archive lookup for markout_v2 (batch 60).

The archive (``data/candles_1m/<COIN>_1m.ndjson``, seeded by
batch 59's ``scripts/collect_1m.py`` and extended by this run)
holds 1m bars the live endpoint can no longer serve: public
``candleSnapshot`` retains only ~5,000 1m bars (~3.5 days), so
by Dec 9 the live 1m grid reaches back only to ~Dec 6, while
the archive reaches Dec 5 03:27 UTC. The archive is the only
way to score 60s markouts for Dec 5-6 fills at all.

``T`` convention: Hyperliquid ``candleSnapshot`` returns ``T``
as the candle's end timestamp (``...59.999``). This module
mirrors ``strategies.markout_scorer.fetch.CandleCache.price_at_ms``
exactly (bisect on ``T``, staleness check ``t - T < interval``)
so archive and live-cache lookups agree by construction — the
60s markout price is the close of the 1m candle containing
``t + horizon``, quantized to the minute grid, whichever source
serves it.

Paths are repo-relative (``Path(__file__).resolve().parents[2]``),
never outside the repo. No network in this module: the archive
files are read from disk; the live fallback lives in the run
script, not here.
"""

from __future__ import annotations

import bisect
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ARCHIVE_DIR = REPO_ROOT / "data" / "candles_1m"
ARCHIVE_COINS = ("BTC", "ETH", "HYPE")
INTERVAL_MS = 60_000


def archive_path(coin: str) -> Path:
    return ARCHIVE_DIR / f"{coin}_1m.ndjson"


def load_archive_bars(coin: str) -> list[dict]:
    """All stored 1m bars for ``coin``, sorted by ``T``.

    Malformed lines are skipped (counted by the caller via the
    returned list length vs the file's line count — this function
    never raises for a bad line). Missing file -> empty list.
    """
    path = archive_path(coin)
    bars: dict[int, dict] = {}
    if not path.exists():
        return []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                bar = json.loads(line)
                t = int(float(bar.get("T", 0) or 0))
                cl = float(bar.get("c", 0) or 0)
            except (ValueError, TypeError, AttributeError):
                continue
            if t <= 0 or cl <= 0:
                continue
            bars[t] = {"T": t, "o": float(bar.get("o", cl) or cl),
                       "h": float(bar.get("h", cl) or cl),
                       "l": float(bar.get("l", cl) or cl), "c": cl}
    return [bars[t] for t in sorted(bars)]


def check_contiguity(bars: list[dict]) -> dict:
    """Contiguity of a sorted bar list: gaps where the next bar's
    ``T`` is not exactly one interval after the previous bar's
    ``T``. Returns {"n_bars", "first_ms", "last_ms", "n_gaps",
    "gaps": [(prev_T, next_T, missing_minutes), ...]} (at most
    the first 10 gaps listed)."""
    out = {"n_bars": len(bars), "first_ms": None, "last_ms": None,
           "n_gaps": 0, "gaps": []}
    if not bars:
        return out
    out["first_ms"] = bars[0]["T"]
    out["last_ms"] = bars[-1]["T"]
    for prev, nxt in zip(bars, bars[1:]):
        step = nxt["T"] - prev["T"]
        if step != INTERVAL_MS:
            out["n_gaps"] += 1
            if len(out["gaps"]) < 10:
                out["gaps"].append(
                    (prev["T"], nxt["T"], step // INTERVAL_MS - 1))
    return out


class ArchiveLookup:
    """Price lookup over the local 1m archive, per coin.

    ``price_at_ms(coin, t_ms)`` returns the close of the 1m
    candle containing ``t_ms`` (same bisect + staleness rule as
    ``CandleCache.price_at_ms``), or None when the archive has
    no covering candle (coin not archived, or ``t_ms`` outside
    the archived span). Never extrapolates.
    """

    def __init__(self, coins=ARCHIVE_COINS):
        self._times: dict[str, list[int]] = {}
        self._closes: dict[str, list[float]] = {}
        self._bars: dict[str, list[dict]] = {}
        for coin in coins:
            bars = load_archive_bars(coin)
            self._bars[coin] = bars
            self._times[coin] = [b["T"] for b in bars]
            self._closes[coin] = [b["c"] for b in bars]

    def coins(self) -> list[str]:
        return sorted(self._times)

    def n_bars(self, coin: str) -> int:
        return len(self._times.get(coin, []))

    def span_ms(self, coin: str) -> tuple[int | None, int | None]:
        times = self._times.get(coin, [])
        if not times:
            return None, None
        return times[0], times[-1]

    def contiguity(self, coin: str) -> dict:
        return check_contiguity(self._bars.get(coin, []))

    def price_at_ms(self, coin: str, t_ms: int) -> float | None:
        times = self._times.get(coin)
        if not times:
            return None
        idx = bisect.bisect_right(times, t_ms) - 1
        if idx < 0:
            return None
        if t_ms - times[idx] >= INTERVAL_MS:
            return None  # gap: do not use a stale price
        return self._closes[coin][idx]
