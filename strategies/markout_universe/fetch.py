"""Universe build + live Hyperliquid fetching for markout_universe.

Universe
--------
* Vault leaders: ``vault_targets.json`` in this package (15 public
  vaults — the live paper tracker's list, copied in-repo so a fresh
  checkout runs; byte-identical to the tracker's file).
* Leaderboard wallets: the Hyperliquid leaderboard is NOT an
  ``/info`` request type — posting ``{"type": "leaderboard"}`` to
  ``/info`` returns 422. The app loads a public static JSON file::

      GET https://stats-data.hyperliquid.xyz/Mainnet/leaderboard

  (~39 MB, ~47.5k rows, probed 2026-12-07). Each row has
  ``ethAddress``, ``accountValue`` (string), ``displayName`` (usually
  null) and ``windowPerformances`` — a list of ``[period, {pnl, roi,
  vlm}]`` pairs for ``day`` / ``week`` / ``month`` / ``allTime``,
  all numbers as strings. Wallets are ranked by 30-day (``month``)
  volume — volume, not PnL, because PnL selects for leverage and
  luck (ledger failure taxonomy) and volume predicts fill counts,
  which is what the persistence test needs.

Fills
-----
``userFillsByTime`` (time-paged), reusing ``markout_scorer``'s
``api_post`` (0.5s pacing, 3 attempts on 429/5xx/drops with
exponential backoff). A chunk returning >= 2,000 fills is
subdivided recursively so the ~2,000-fill cap can never silently
truncate a window; fills are deduplicated by ``tid``. Every wallet
fetch records chunks / subdivisions / truncation / errors, and the
run stops fetching (not scoring) when the timebox expires.

No pandas in this module — stdlib + the markout_scorer imports
only, so there is nothing pandas-version-sensitive here.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request

from strategies.markout_scorer.fetch import api_post, ms_to_iso  # noqa: F401  (re-exported)

# Two adjacent 10-day windows ending 2026-12-07 14:00 UTC.
# Verified with `date -d` (UTC): 2026-11-17 14:00 = 1794924000,
# 2026-11-27 14:00 = 1795788000, 2026-12-07 14:00 = 1796652000.
W1_START_MS = 1794924000000  # 2026-11-17 14:00 UTC
W1_END_MS = 1795788000000    # 2026-11-27 14:00 UTC
W2_START_MS = W1_END_MS
W2_END_MS = 1796652000000    # 2026-12-07 14:00 UTC

WINDOW_LABELS = {"W1": (W1_START_MS, W1_END_MS), "W2": (W2_START_MS, W2_END_MS)}

LEADERBOARD_URL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
DEFAULT_TARGETS_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "vault_targets.json")

FILLS_CAP = 2000            # userFillsByTime returns at most ~2,000 rows
CHUNK_MS = 10 * 24 * 3600 * 1000  # 10-day chunks (one per window)
MIN_CHUNK_MS = 60_000       # never subdivide below a 60s chunk
MAX_CHUNKS_PER_WALLET = 64  # per-wallet chunk budget; excess is recorded
LEADERBOARD_TIMEOUT_S = 180

# The ledger's experiment #2 targets "~500 leaderboard wallets + all
# vault leaders". Fetch cost (0.5s pacing + subdivision) caps what
# one 25-minute run can attempt; 80 leaderboard wallets + 15 vaults
# is the run's default — the run reports attempted vs usable, and a
# later run can raise --top-leaderboard.
DEFAULT_TOP_LEADERBOARD = 80


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def is_valid_address(address) -> bool:
    return (isinstance(address, str) and address.startswith("0x")
            and len(address) == 42)


# ------------------------------------------------------------ vaults ---


def load_vault_wallets(path: str = DEFAULT_TARGETS_PATH) -> list:
    """Vault leaders from ``vault_targets.json``: [(label, address)].

    The default is the in-repo copy (same 15 public vaults as the
    live paper tracker's list); pass ``path`` to use another file.
    Entries with malformed addresses are skipped (recorded in the
    returned list's caller-visible count only — the file is read-only
    here, never modified).
    """
    with open(path) as fh:
        data = json.load(fh)
    out = []
    for w in data.get("wallets", []):
        address = str(w.get("address", "") or "")
        label = str(w.get("label", "") or address)
        if not is_valid_address(address):
            continue
        out.append((label, address.lower()))
    return out


# -------------------------------------------------------- leaderboard ---


def fetch_leaderboard_rows(url: str = LEADERBOARD_URL,
                           urlopen=None) -> list:
    """GET the leaderboard JSON file; return its ``leaderboardRows``.

    ``urlopen`` is injectable for tests (defaults to
    ``urllib.request.urlopen``). Raises on HTTP/parse failure — the
    caller records it and falls back to the vault-only universe.
    """
    opener = urlopen or urllib.request.urlopen
    req = urllib.request.Request(
        url, headers={"User-Agent": "markout-universe/1.0"})
    with opener(req, timeout=LEADERBOARD_TIMEOUT_S) as resp:
        data = json.loads(resp.read().decode())
    rows = data.get("leaderboardRows", []) if isinstance(data, dict) else []
    return [r for r in rows if isinstance(r, dict)]


def window_stats(row: dict, period: str) -> dict:
    """``{pnl, roi, vlm}`` floats for one leaderboard window period.

    Returns {} when the row has no such period. Numbers arrive as
    strings in the file; they are parsed to float here.
    """
    for entry in row.get("windowPerformances", []) or []:
        if not isinstance(entry, (list, tuple)) or len(entry) != 2:
            continue
        if entry[0] != period:
            continue
        stats = entry[1] if isinstance(entry[1], dict) else {}
        return {k: _num(stats.get(k)) for k in ("pnl", "roi", "vlm")}
    return {}


def rank_leaderboard_wallets(rows: list, top_n: int = DEFAULT_TOP_LEADERBOARD,
                             period: str = "month", metric: str = "vlm",
                             exclude_addresses=()) -> list:
    """Top ``top_n`` leaderboard wallets by ``metric`` in ``period``.

    Returns [(label, address)] ranked best-first. Rows with a bad
    address, a missing period, or an address in ``exclude_addresses``
    are skipped. Label is the row's ``displayName`` when present,
    else ``LB#<rank> <0x....>`` (rank = 1-based position in the
    ranked list, before exclusions are applied).
    """
    excluded = {str(a).lower() for a in exclude_addresses}
    scored = []
    for rank, row in enumerate(rows, start=1):
        address = str(row.get("ethAddress", "") or "")
        if not is_valid_address(address) or address.lower() in excluded:
            continue
        stats = window_stats(row, period)
        if metric not in stats:
            continue
        scored.append((stats[metric], rank, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    out = []
    for value, rank, row in scored[:top_n]:
        address = str(row["ethAddress"]).lower()
        name = row.get("displayName")
        label = (str(name) if name else f"LB#{rank} {address[:10]}")
        out.append((label, address))
    return out


def build_universe(targets_path: str = DEFAULT_TARGETS_PATH,
                   top_leaderboard: int = DEFAULT_TOP_LEADERBOARD,
                   leaderboard_rows=None) -> dict:
    """Build the wallet universe: vaults + top leaderboard wallets.

    Returns {"vaults": [...], "leaderboard": [...], "universe": [...],
    "leaderboard_error": None | str}. ``leaderboard_rows`` injects
    pre-fetched rows (tests); otherwise the file is fetched live.
    """
    vaults = load_vault_wallets(targets_path)
    vault_addresses = {addr for _, addr in vaults}
    leaderboard_error = None
    leaderboard = []
    try:
        rows = (leaderboard_rows if leaderboard_rows is not None
                else fetch_leaderboard_rows())
        leaderboard = rank_leaderboard_wallets(
            rows, top_n=top_leaderboard,
            exclude_addresses=vault_addresses)
    except Exception as exc:  # noqa: BLE001 - recorded, vaults still run
        leaderboard_error = f"{type(exc).__name__}: {exc}"
    universe = vaults + leaderboard
    return {"vaults": vaults, "leaderboard": leaderboard,
            "universe": universe, "leaderboard_error": leaderboard_error}


# -------------------------------------------------------------- fills ---


def _fill_key(fill: dict):
    tid = fill.get("tid")
    if tid is not None:
        return ("tid", str(tid))
    return ("raw", str(fill.get("coin", "")), str(fill.get("time", "")),
            str(fill.get("px", "")), str(fill.get("sz", "")))


def fetch_fills_paged(address: str, start_ms: int, end_ms: int,
                      deadline: float | None = None) -> dict:
    """Every fill for ``address`` in [start_ms, end_ms) via
    ``userFillsByTime`` in 10-day chunks.

    Returns {"fills": [...], "meta": {...}} where fills are sorted
    ascending by time and deduplicated by ``tid``. ``meta`` records
    chunks requested, subdivisions (a chunk hitting the 2,000-fill
    cap is split in half and re-fetched), truncated 60s chunks that
    still hit the cap, per-chunk errors, and whether the timebox
    stopped the fetch early (``timed_out`` — partial fills are still
    returned and flagged, never silently treated as complete).
    """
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
            raw = api_post({"type": "userFillsByTime", "user": address,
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


def fetch_wallet_fills(address: str, start_ms: int = W1_START_MS,
                       end_ms: int = W2_END_MS,
                       deadline: float | None = None) -> dict:
    """Fetch one wallet's fills over the full two-window range.

    Returns {"fills": [...], "error": None | str, "meta": {...}}.
    ``error`` is only set when the whole fetch failed before any
    chunk ran; per-chunk failures live in ``meta["errors"]`` and the
    partial fill set is still returned.
    """
    try:
        res = fetch_fills_paged(address, start_ms, end_ms, deadline)
    except Exception as exc:  # noqa: BLE001 - recorded, run continues
        return {"fills": [], "error": f"{type(exc).__name__}: {exc}",
                "meta": {"chunks": 0, "subdivisions": 0,
                         "truncated_chunks": [], "errors": [],
                         "timed_out": False}}
    return {"fills": res["fills"], "error": None, "meta": res["meta"]}


def fetch_universe_fills(universe, start_ms: int = W1_START_MS,
                         end_ms: int = W2_END_MS,
                         deadline: float | None = None,
                         progress=None) -> dict:
    """Fetch fills for every (label, address) in ``universe``.

    Returns {label: fetch result}. Stops starting new wallets when
    the timebox expires; wallets never started are recorded with
    ``error: "not_attempted (timebox)"`` so attempted-vs-usable is
    honest. One dead wallet never kills the run.
    """
    out = {}
    for label, address in universe:
        if deadline is not None and time.monotonic() > deadline:
            out[label] = {"fills": [], "error": "not_attempted (timebox)",
                          "meta": {"chunks": 0, "subdivisions": 0,
                                   "truncated_chunks": [], "errors": [],
                                   "timed_out": True}}
            continue
        res = fetch_wallet_fills(address, start_ms, end_ms, deadline)
        out[label] = res
        if progress is not None:
            progress(label, res)
    return out
