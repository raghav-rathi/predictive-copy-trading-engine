"""Daily cross-sectional top-wallet flow (batch 59).

Ledger research review #7: order-flow imbalance predicts at seconds
horizons — the wrong fight for this machine as a taker. The daily /
weekly cross-sectional version (aggregate top-wallet flow per coin)
is latency-insensitive and worth testing as a gate on directional
entries.

Definitions (fixed a priori, nothing tuned to PnL):

* Universe: the 15 public vault wallets in
  ``strategies/markout_universe/vault_targets.json`` — the same list
  the live paper tracker and the markout scorer use.
* Signed net flow for coin C on UTC day D: the sum over all 15
  wallets of ``signed_notional`` over every fill in C on day D,
  where ``signed_notional = sign * px * sz`` and ``sign`` comes
  from :func:`strategies.slow_copy_book.eligibility.side_sign`:
  ``dir`` first ("Open Long" / "Close Short" = buy +1;
  "Open Short" / "Close Long" = sell -1), falling back to
  Hyperliquid ``side`` ("B" = bid / buy +1, "A" = ask / sell -1).
  This is the batch-57/58-corrected convention: side "A" is the
  ASK side (the taker sold). Do NOT use
  ``fade_loser_book.eligibility.parse_fill`` — its docstring and
  sign are backwards (it signs "A" as a buy); that bug inverted
  batch 57's fade book and was corrected by batch 58 (see the
  ledger's "Correction — batch 57 fade record").
* Flow z-score for day D: ``z(D) = (F(D-1) - mean(F[D-31:D-1]))
  / std(F[D-31:D-1])`` — the LAST COMPLETED day's flow, normalized
  against the trailing 30 days before it. Using D-1 (not D) is
  deliberate: at any hour of day D the flow of D-1 is fully known,
  so the gate never peeks at fills that have not happened yet,
  including for hammer signals that can fire mid-day. z is NaN for
  the first 31 days of the window (the value day plus 30 prior
  days); the first gated day is day 32. Before that the gate vetoes
  (conservative, recorded).
* A UTC day with no fills for a coin is a real zero (0.0 net flow),
  not a missing value — the 15-wallet aggregate is active every day
  of the window (verified in the fetch log).

Fetching (runner only, never at import/test time): ``userFillsByTime``
in 10-day chunks, 0.5s pacing + 3-attempt retry/backoff via
``markout_scorer.fetch.api_post`` (same helper the markout universe
uses). A chunk returning >= 2,000 fills is subdivided recursively so
the ~2,000-fill cap can never silently truncate a window; fills are
deduplicated by ``tid``. Every wallet fetch records chunks /
subdivisions / truncation / errors, and the run stops starting new
wallets when the timebox expires (partial fills are still returned
and flagged, never silently treated as complete).

No pandas-version-sensitive constructs: no string-to-NaN
comparisons, NaN guarded explicitly (CI runs pandas 3 / numpy 2.5.5).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.markout_scorer.fetch import api_post, ms_to_iso
from strategies.slow_copy_book.eligibility import side_sign

REPO_ROOT = Path(__file__).resolve().parents[2]
VAULT_TARGETS_PATH = (
    REPO_ROOT / "strategies" / "markout_universe" / "vault_targets.json"
)
DATA_DIR = Path(__file__).resolve().parent
DAILY_FLOWS_PATH = DATA_DIR / "daily_flows.json"

# Batch-59 backtest window, re-derived from today's date (never reuse
# an old batch's constants): t in [1773525600000, 1796738400000)
# = 2026-03-14 22:00 UTC -> 2026-12-08 14:00 UTC exclusive.
START_MS = 1773525600000
END_MS = 1796738400000
COINS = ["BTC", "ETH", "HYPE"]
TRAILING_DAYS = 30  # z-score trailing window (days), fixed a priori
Z_THRESHOLD = 0.0   # gate threshold, fixed a priori (never tuned)

FILLS_CAP = 2000            # userFillsByTime returns at most ~2,000 rows
CHUNK_MS = 10 * 24 * 3600 * 1000  # 10-day chunks
MIN_CHUNK_MS = 60_000       # never subdivide below a 60s chunk
MAX_CHUNKS_PER_WALLET = 256  # per-wallet chunk budget; excess is recorded
FETCH_TIMEBOX_S = 1500       # 25 minutes for the whole universe fetch


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def load_vault_wallets(path: str | Path = VAULT_TARGETS_PATH) -> list:
    """The 15 vault leaders: [(label, address)] from vault_targets.json."""
    with open(path) as fh:
        data = json.load(fh)
    out = []
    for w in data.get("wallets", []):
        address = str(w.get("address", "") or "")
        label = str(w.get("label", "") or address)
        if not (isinstance(address, str) and address.startswith("0x")
                and len(address) == 42):
            continue
        out.append((label, address.lower()))
    return out


# ------------------------------------------------------------- signing ---


def signed_notional(fill: dict) -> tuple[float, int]:
    """(signed notional USD, sign) for one raw fill.

    Sign from ``side_sign`` (dir-first, batch-58-corrected), with one
    explicit addition: Hyperliquid flip dirs — "Long > Short" flips
    long to short (net sell, -1) and "Short > Long" flips short to
    long (net buy, +1). ``side_sign`` checks "Long" before "Short",
    so it mis-signs "Short > Long" as -1; the explicit branch here
    fixes that (flip fills are rare — 1 in ~400 probed — but real).
    Fills whose direction is unreadable get sign 0 and contribute
    nothing; the caller counts them.
    """
    direction = str(fill.get("dir", "") or "")
    if direction == "Long > Short":
        sign = -1
    elif direction == "Short > Long":
        sign = 1
    else:
        sign = side_sign(fill)
    if sign == 0:
        return 0.0, 0
    notional = _num(fill.get("px")) * abs(_num(fill.get("sz")))
    return sign * notional, sign


# ------------------------------------------------------------- fetching ---


def _fill_key(fill: dict):
    tid = fill.get("tid")
    if tid is not None:
        return ("tid", str(tid))
    return ("raw", str(fill.get("coin", "")), str(fill.get("time", "")),
            str(fill.get("px", "")), str(fill.get("sz", "")))


def fetch_fills_paged(address: str, start_ms: int, end_ms: int,
                      deadline: float | None = None,
                      post=None) -> dict:
    """Every fill for ``address`` in [start_ms, end_ms).

    ``post`` is injectable for tests (defaults to ``api_post``).
    Returns {"fills": [...], "meta": {...}} with fills sorted
    ascending by time and deduplicated by ``tid``; ``meta`` records
    chunks, subdivisions, truncated chunks, per-chunk errors, and
    whether the timebox stopped the fetch early.
    """
    post_fn = post or api_post
    seen: dict = {}
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": [],
            "errors": [], "timed_out": False}

    def _fetch_range(lo: int, hi: int) -> None:
        if meta["chunks"] >= MAX_CHUNKS_PER_WALLET:
            meta["truncated_chunks"].append((lo, hi, "chunk budget"))
            return
        if deadline is not None and time.monotonic() > deadline:
            meta["timed_out"] = True
            return
        try:
            raw = post_fn({"type": "userFillsByTime", "user": address,
                           "startTime": int(lo), "endTime": int(hi)})
        except Exception as exc:  # noqa: BLE001 - recorded, range skipped
            meta["errors"].append(
                f"{ms_to_iso(lo)}-{ms_to_iso(hi)}: "
                f"{type(exc).__name__}: {exc}")
            return
        meta["chunks"] += 1
        fills = raw if isinstance(raw, list) else []
        fills = [f for f in fills if isinstance(f, dict)]
        if len(fills) >= FILLS_CAP and hi - lo > MIN_CHUNK_MS:
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= FILLS_CAP:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[_fill_key(f)] = f

    lo = start_ms
    while lo < end_ms:
        hi = min(lo + CHUNK_MS, end_ms)
        _fetch_range(lo, hi)
        if meta["timed_out"]:
            break
        lo = hi

    fills = sorted(seen.values(),
                   key=lambda f: int(float(f.get("time", 0) or 0)))
    return {"fills": fills, "meta": meta}


def fetch_all_wallets(wallets, start_ms: int = START_MS,
                      end_ms: int = END_MS,
                      timebox_s: float = FETCH_TIMEBOX_S,
                      post=None) -> dict:
    """Fetch fills for every (label, address) in ``wallets``.

    Returns {label: {"fills": [...], "error": None | str, "meta": {...},
    "address": str}}. Stops starting new wallets when the timebox
    expires; wallets never started are recorded with
    ``error: "not_attempted (timebox)"``. One dead wallet never kills
    the run.
    """
    deadline = time.monotonic() + timebox_s
    out = {}
    for label, address in wallets:
        if time.monotonic() > deadline:
            out[label] = {"fills": [], "error": "not_attempted (timebox)",
                          "address": address,
                          "meta": {"chunks": 0, "subdivisions": 0,
                                   "truncated_chunks": [], "errors": [],
                                   "timed_out": True}}
            continue
        try:
            res = fetch_fills_paged(address, start_ms, end_ms,
                                    deadline, post=post)
            out[label] = {"fills": res["fills"], "error": None,
                          "address": address, "meta": res["meta"]}
        except Exception as exc:  # noqa: BLE001 - recorded, run continues
            out[label] = {"fills": [], "error": f"{type(exc).__name__}: {exc}",
                          "address": address,
                          "meta": {"chunks": 0, "subdivisions": 0,
                                   "truncated_chunks": [], "errors": [],
                                   "timed_out": False}}
    return out


# ---------------------------------------------------------- aggregation ---


def _utc_day(ms: int) -> pd.Timestamp:
    return pd.Timestamp(ms, unit="ms", tz="UTC").floor("D")


def daily_flows(fills_by_label: dict, coins=COINS,
                start_ms: int = START_MS,
                end_ms: int = END_MS) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Aggregate fills into per-coin daily signed net flow.

    Returns (flows, counts, stats) where ``flows`` is a DataFrame
    indexed by UTC date (tz-aware midnight) with one column per coin
    (signed net notional USD, 0.0 on days with no fills), ``counts``
    is the same-shaped frame of fill counts, and ``stats`` records
    total fills, fills in tracked coins, fills with unreadable
    direction (sign 0, contributing nothing), and fills in untracked
    coins (ignored by the gate).
    """
    days = pd.date_range(_utc_day(start_ms), _utc_day(end_ms - 1),
                         freq="D", tz="UTC")
    flows = pd.DataFrame(0.0, index=days, columns=list(coins))
    counts = pd.DataFrame(0, index=days, columns=list(coins))
    stats = {"total_fills": 0, "tracked_fills": 0, "unsigned_fills": 0,
             "untracked_coin_fills": 0, "wallets": {}}
    for label, result in fills_by_label.items():
        fills = result.get("fills", []) if isinstance(result, dict) else []
        w_stats = {"fills": len(fills), "tracked": 0, "unsigned": 0,
                   "untracked": 0}
        for f in fills:
            if not isinstance(f, dict):
                continue
            stats["total_fills"] += 1
            coin = str(f.get("coin", "") or "")
            if coin not in coins:
                stats["untracked_coin_fills"] += 1
                w_stats["untracked"] += 1
                continue
            stats["tracked_fills"] += 1
            w_stats["tracked"] += 1
            signed, sign = signed_notional(f)
            if sign == 0:
                stats["unsigned_fills"] += 1
                w_stats["unsigned"] += 1
                continue
            try:
                t_ms = int(float(f.get("time", 0) or 0))
            except (TypeError, ValueError):
                continue
            if t_ms <= 0:
                continue
            day = _utc_day(t_ms)
            if day not in flows.index:
                continue
            flows.at[day, coin] += signed
            counts.at[day, coin] += 1
        stats["wallets"][label] = w_stats
    return flows, counts, stats


def flow_z(flows: pd.DataFrame,
           trailing_days: int = TRAILING_DAYS) -> pd.DataFrame:
    """Flow z-score per coin per UTC day.

    ``z(D) = (F(D-1) - mean(F[D-31:D-1])) / std(F[D-31:D-1])`` with
    sample std (ddof=1): the last completed day's flow against the
    trailing ``trailing_days`` days before it. NaN until a full
    trailing window exists, and NaN where the trailing std is 0
    (a flat flow history carries no signal). No lookahead: z(D)
    uses only flows through day D-1.
    """
    shifted = flows.shift(1)          # value: last completed day's flow
    prior = shifted.shift(1)          # window: the trailing days BEFORE it
    mean = prior.rolling(trailing_days).mean()
    std = prior.rolling(trailing_days).std(ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = (shifted - mean) / std
    z = z.replace([np.inf, -np.inf], np.nan)
    # Guard explicitly: zero-std / empty windows stay NaN, never 0.
    z = z.where(std.notna() & (std > 0))
    return z


# ------------------------------------------------------------ persistence ---


def save_daily_flows(flows: pd.DataFrame, counts: pd.DataFrame,
                     stats: dict, fetch_log: dict,
                     path: str | Path = DAILY_FLOWS_PATH) -> None:
    """Persist daily flows + counts + fetch log as JSON."""
    payload = {
        "start_ms": START_MS,
        "end_ms": END_MS,
        "coins": list(flows.columns),
        "dates": [d.strftime("%Y-%m-%d") for d in flows.index],
        "flows": {c: [float(v) for v in flows[c]] for c in flows.columns},
        "counts": {c: [int(v) for v in counts[c]] for c in counts.columns},
        "stats": stats,
        "fetch_log": fetch_log,
    }
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=1, default=str)


def load_daily_flows(path: str | Path = DAILY_FLOWS_PATH):
    """Load a saved daily-flows file. Returns (flows, counts, payload)."""
    with open(path) as fh:
        payload = json.load(fh)
    index = pd.DatetimeIndex(
        [pd.Timestamp(d, tz="UTC") for d in payload["dates"]])
    flows = pd.DataFrame({c: payload["flows"][c] for c in payload["coins"]},
                         index=index)
    counts = pd.DataFrame({c: payload["counts"][c] for c in payload["coins"]},
                          index=index)
    return flows, counts, payload
