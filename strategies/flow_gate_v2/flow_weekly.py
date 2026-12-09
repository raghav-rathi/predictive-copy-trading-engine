"""Weekly cross-sectional top-wallet flow (batch 60).

Batch 59's daily flow gate FAILED: the daily cross-sectional
top-wallet flow z destroyed ``day_of_week_effect`` (+$6,166 ->
-$288) and halved ``hammer``. The ledger's research review #7
wording was "the daily/weekly cross-sectional version
(aggregate top-wallet flow per coin) is latency-insensitive and
worth testing as a gate" — the DAILY version is now falsified,
so this package tests the WEEKLY version, with nothing else
changed: same 15-vault universe, same fill-signing rules
(dir-first, batch-58-corrected), same gate rule (longs only
when z > 0, shorts only when z < 0), same window (extended by
one day), same cost models.

Definitions (fixed a priori, nothing tuned to PnL):

* Universe: the 15 public vault wallets in
  ``strategies/markout_universe/vault_targets.json`` — the same
  list the live paper tracker and the markout scorer use.
* Daily signed net flow per coin: imported from batch 59
  (``strategies.wallet_flow_gate.flow.daily_flows``) — the
  cached ``daily_flows.json`` (Mar 14 -> Dec 8 14:00 UTC) is
  reused read-only, and the increment [Dec 8 00:00, Dec 9
  14:00) is fetched fresh so Dec 8 becomes a complete day and
  Dec 9 (partial, 00:00-14:00) is recorded. The cached Dec 8
  row is partial (00:00-14:00 only) and is REPLACED by the
  freshly fetched full day — never added to.
* Weekly flow W(D): the rolling 7-day sum of daily flows
  ending on day D (``daily.rolling(7).sum()``).
* Weekly flow z-score for day D: ``z(D) = (W(D-1) -
  mean(W[D-31:D-1])) / std(W[D-31:D-1])`` — the LAST COMPLETED
  week's flow, normalized against the trailing 30 weekly
  observations before it. This mirrors batch 59's daily
  ``flow_z`` exactly, with the 7-day aggregate in place of the
  daily flow. Using D-1 (not D) is deliberate: at any hour of
  day D the flow of the week ending D-1 is fully known, so the
  gate never peeks at fills that have not happened yet. z is
  NaN for the first 31 days of the window; before that the gate
  vetoes (conservative, recorded).
* A UTC day with no fills for a coin is a real zero (0.0 net
  flow), not a missing value.

Fetching (runner only, never at import/test time): the same
``userFillsByTime`` paged fetch batch 59 used
(``wallet_flow_gate.flow.fetch_fills_paged``), 10-day chunks,
0.5s pacing + 3-attempt retry/backoff via
``markout_scorer.fetch.api_post``. The increment is 38 hours,
so one chunk per wallet. A failed wallet/range is recorded
and retried once by the runner; a range that still fails is
reported in the fetch log and the affected day is flagged —
never silently treated as complete.

No pandas-version-sensitive constructs: no string-to-NaN
comparisons, NaN guarded explicitly (CI runs pandas 3 /
numpy 2.5.5).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from strategies.wallet_flow_gate import flow as daily_flow

REPO_ROOT = Path(__file__).resolve().parents[2]
INFO_URL = "https://api.hyperliquid.xyz/info"
CACHED_DAILY_FLOWS_PATH = (
    REPO_ROOT / "strategies" / "wallet_flow_gate" / "daily_flows.json"
)
DATA_DIR = Path(__file__).resolve().parent
WEEKLY_FLOWS_PATH = DATA_DIR / "weekly_flows.json"

# Batch-60 backtest window, re-derived from today's date (never reuse
# an old batch's constants): t in [1773525600000, 1796824800000)
# = 2026-03-14 22:00 UTC -> 2026-12-09 14:00 UTC exclusive.
START_MS = 1773525600000
END_MS = 1796824800000
COINS = ["BTC", "ETH", "HYPE"]

# Increment fetch: rebuild Dec 8 as a full day (the cached row is
# partial, 00:00-14:00 only) and record Dec 9 (partial, 00:00-14:00).
INCREMENT_START_MS = 1796688000000  # 2026-12-08T00:00:00Z
INCREMENT_END_MS = 1796824800000    # 2026-12-09T14:00:00Z
TRAILING_WEEKS = 30  # z-score trailing window (weekly observations)
WINDOW_DAYS = 7      # weekly aggregation window (days), fixed a priori
Z_THRESHOLD = 0.0    # gate threshold, fixed a priori (never tuned)


def weekly_flows(daily: pd.DataFrame,
                 window_days: int = WINDOW_DAYS) -> pd.DataFrame:
    """Rolling 7-day sum of daily flows: W(D) = sum of the 7 daily
    flows ending on day D. NaN for the first ``window_days - 1``
    days (no full week yet)."""
    return daily.rolling(window_days).sum()


def weekly_flow_z(weekly: pd.DataFrame,
                  trailing_weeks: int = TRAILING_WEEKS) -> pd.DataFrame:
    """Weekly flow z-score per coin per UTC day.

    ``z(D) = (W(D-1) - mean(W[D-31:D-1])) / std(W[D-31:D-1])``
    with sample std (ddof=1): the last completed week's flow
    against the trailing ``trailing_weeks`` weekly observations
    before it. Exact mirror of batch 59's ``flow.flow_z`` with
    the weekly aggregate in place of the daily flow. NaN until
    a full trailing window exists, and NaN where the trailing
    std is 0. No lookahead: z(D) uses only flows through day
    D-1.
    """
    shifted = weekly.shift(1)         # value: last completed week's flow
    prior = shifted.shift(1)          # window: the trailing weeks BEFORE it
    mean = prior.rolling(trailing_weeks).mean()
    std = prior.rolling(trailing_weeks).std(ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = (shifted - mean) / std
    z = z.replace([np.inf, -np.inf], np.nan)
    # Guard explicitly: zero-std / empty windows stay NaN, never 0.
    z = z.where(std.notna() & (std > 0))
    return z


# ------------------------------------------------------------ increment ---


def curl_post(payload: dict, timeout_s: int = 30) -> object:
    """POST one JSON payload to the Hyperliquid info endpoint via
    curl (fallback transport).

    Probed 2026-12-09: urllib through the egress proxy fails
    large ``userFillsByTime`` responses with IncompleteRead at
    varying byte counts (and once with HTTP 429), while curl
    through the same proxy returns the identical payloads
    complete in <1s. curl reads the proxy (including its auth)
    from the environment itself; nothing secret appears on the
    command line. Raises on non-zero exit, empty output, or
    unparseable JSON. Runner-only — never called from tests.
    """
    import shutil
    import subprocess

    curl = shutil.which("curl")
    if curl is None:
        raise RuntimeError("curl not available for fallback transport")
    # -f: fail on HTTP errors (429/5xx) instead of returning the
    # error body as a successful response. Without it, a 429
    # JSON error object parses fine and the caller would mistake
    # it for "0 fills" — exactly the silent-empty failure this
    # fallback exists to avoid.
    proc = subprocess.run(
        [curl, "-s", "-f", "-m", str(timeout_s), "-X", "POST",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload), INFO_URL],
        capture_output=True, text=True, timeout=timeout_s + 10)
    if proc.returncode != 0:
        raise RuntimeError(
            f"curl exit {proc.returncode}: {proc.stderr.strip()[:200]}")
    if not proc.stdout.strip():
        raise RuntimeError("curl returned empty output")
    return json.loads(proc.stdout)


def fetch_fills_paged_curl(address: str, start_ms: int, end_ms: int,
                           chunk_ms: int = 10 * 24 * 3600 * 1000) -> dict:
    """Every fill for ``address`` in [start_ms, end_ms), via curl.

    Same contract as
    ``strategies.wallet_flow_gate.flow.fetch_fills_paged``
    (fills sorted ascending by time, deduplicated by ``tid``;
    meta with chunks / subdivisions / truncated chunks /
    errors), but transported by :func:`curl_post` instead of
    urllib. Used only as the retry fallback when the urllib
    fetch for a wallet fails.
    """
    seen: dict = {}
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": [],
            "errors": [], "timed_out": False, "transport": "curl"}

    def _key(fill: dict):
        tid = fill.get("tid")
        if tid is not None:
            return ("tid", str(tid))
        return ("raw", str(fill.get("coin", "")), str(fill.get("time", "")),
                str(fill.get("px", "")), str(fill.get("sz", "")))

    def _fetch_range(lo: int, hi: int) -> None:
        if meta["chunks"] >= 256:
            meta["truncated_chunks"].append((lo, hi, "chunk budget"))
            return
        try:
            raw = curl_post({"type": "userFillsByTime", "user": address,
                             "startTime": int(lo), "endTime": int(hi)})
        except Exception as exc:  # noqa: BLE001 - recorded, range skipped
            meta["errors"].append(
                f"{daily_flow.ms_to_iso(lo)}-{daily_flow.ms_to_iso(hi)}: "
                f"{type(exc).__name__}: {exc}")
            return
        meta["chunks"] += 1
        if not isinstance(raw, list):
            # An error object (or anything non-list) is a failed
            # chunk, never "0 fills": recording it keeps a
            # rate-limit from silently emptying a wallet's window.
            meta["errors"].append(
                f"{daily_flow.ms_to_iso(lo)}-{daily_flow.ms_to_iso(hi)}: "
                f"non-list response: {str(raw)[:200]}")
            return
        fills = [f for f in raw if isinstance(f, dict)]
        if len(fills) >= 2000 and hi - lo > 60_000:
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= 2000:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[_key(f)] = f

    lo = start_ms
    while lo < end_ms:
        hi = min(lo + chunk_ms, end_ms)
        _fetch_range(lo, hi)
        lo = hi

    fills = sorted(seen.values(),
                   key=lambda f: int(float(f.get("time", 0) or 0)))
    return {"fills": fills, "meta": meta}


def load_cached_daily_flows(path: str | Path = CACHED_DAILY_FLOWS_PATH):
    """Batch 59's daily flows (read-only source). Returns
    (flows, counts, payload)."""
    return daily_flow.load_daily_flows(path)


def fetch_increment(wallets=None, post=None) -> dict:
    """Fetch fills for every vault wallet in the increment window.

    Returns {label: {"fills": [...], "error": None | str, "meta":
    {...}, "address": str}}. One dead wallet never kills the run;
    failures are recorded for the runner's retry pass.
    """
    if wallets is None:
        wallets = daily_flow.load_vault_wallets()
    return daily_flow.fetch_all_wallets(
        wallets, INCREMENT_START_MS, INCREMENT_END_MS, post=post)


def merge_increment(cached_flows: pd.DataFrame,
                    cached_counts: pd.DataFrame,
                    fetched: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Rebuild Dec 8 (full) + Dec 9 (partial) from fresh fills and
    merge into the cached daily flows.

    The cached Dec 8 row is partial (00:00-14:00 only) and is
    REPLACED by the freshly aggregated full day; Dec 9 is
    appended. Returns (flows, counts, stats) over the merged
    frame. The input frames are not modified.
    """
    inc_flows, inc_counts, inc_stats = daily_flow.daily_flows(
        fetched, start_ms=INCREMENT_START_MS, end_ms=INCREMENT_END_MS)
    flows = cached_flows.copy()
    counts = cached_counts.copy()
    for day in inc_flows.index:
        flows.loc[day] = inc_flows.loc[day]
        counts.loc[day] = inc_counts.loc[day]
    flows = flows.sort_index()
    counts = counts.sort_index()
    inc_stats["increment_days"] = [d.strftime("%Y-%m-%d")
                                   for d in inc_flows.index]
    inc_stats["dec8_replaced_partial"] = True
    inc_stats["dec9_partial_through"] = "2026-12-09T14:00:00Z"
    return flows, counts, inc_stats


# ------------------------------------------------------------ persistence ---


def save_weekly_flows(daily: pd.DataFrame, weekly: pd.DataFrame,
                      z: pd.DataFrame, counts: pd.DataFrame,
                      stats: dict, fetch_log: dict,
                      path: str | Path = WEEKLY_FLOWS_PATH) -> None:
    """Persist daily + weekly flows, z-scores, and the fetch log."""
    payload = {
        "start_ms": START_MS,
        "end_ms": END_MS,
        "window_days": WINDOW_DAYS,
        "trailing_weeks": TRAILING_WEEKS,
        "coins": list(daily.columns),
        "dates": [d.strftime("%Y-%m-%d") for d in daily.index],
        "daily_flows": {c: [float(v) for v in daily[c]]
                        for c in daily.columns},
        "weekly_flows": {c: [None if pd.isna(v) else float(v)
                             for v in weekly[c]]
                         for c in weekly.columns},
        "weekly_z": {c: [None if pd.isna(v) else float(v)
                         for v in z[c]] for c in z.columns},
        "counts": {c: [int(v) for v in counts[c]] for c in counts.columns},
        "stats": stats,
        "fetch_log": fetch_log,
    }
    with open(path, "w") as fh:
        json.dump(payload, fh, indent=1, default=str)


def load_weekly_flows(path: str | Path = WEEKLY_FLOWS_PATH):
    """Load a saved weekly-flows file. Returns
    (daily, weekly, z, counts, payload)."""
    with open(path) as fh:
        payload = json.load(fh)
    index = pd.DatetimeIndex(
        [pd.Timestamp(d, tz="UTC") for d in payload["dates"]])
    daily = pd.DataFrame({c: payload["daily_flows"][c]
                          for c in payload["coins"]}, index=index)
    weekly = pd.DataFrame({c: payload["weekly_flows"][c]
                           for c in payload["coins"]}, index=index)
    z = pd.DataFrame({c: payload["weekly_z"][c]
                      for c in payload["coins"]}, index=index)
    counts = pd.DataFrame({c: payload["counts"][c]
                           for c in payload["coins"]}, index=index)
    return daily, weekly, z, counts, payload
