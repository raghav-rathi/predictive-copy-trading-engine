"""Run the markout_v2 persistence test end to end (batch 60).

Run from the repo root::

    python3 -m strategies.markout_v2.run_markout_v2
    python3 -m strategies.markout_v2.run_markout_v2 --timebox-minutes 45 --top-leaderboard 80

This script MAY hit the network (it is a run script, not a test):
it verifies 1m candle retention live, fetches fills for the 15
public vault wallets plus the top-80 leaderboard wallets by
30-day volume, scores signed markouts at 60s / 300s / 600s over
two adjacent 10-day windows, and prints the per-wallet table
plus the Spearman persistence result. It also re-runs the gate
on the archive-span replication split (R1/R2 below), where the
60s horizon actually has coverage in both windows, and
re-queries three wallets' 24h fill slices twice to evidence
the batch-59 ``userFillsByTime`` time-variance finding.
Results are written to ``results.json`` next to this file.

Windows (verified with ``date -d``, UTC):

    W1 2026-11-19 14:00 -> 2026-11-29 14:00 UTC  (10 days)
    W2 2026-11-29 14:00 -> 2026-12-09 14:00 UTC  (10 days)

Replication split (archive span, 60s-coverage in both halves):

    R1 2026-12-05 03:28 -> 2026-12-07 08:44 UTC  (~53.3h)
    R2 2026-12-07 08:44 -> 2026-12-09 14:00 UTC  (~53.3h)

Price grids: 60s from the local 1m archive (BTC/ETH/HYPE,
Dec 5 03:27 -> Dec 9 14:27 UTC) with a live 1m cache fallback
for other coins; 300s/600s from the live 5m cache (servable
from ~Nov 22 — W1's first ~3 days have no 5m coverage, which
is reported as coverage, never extrapolated).

Live-fetch timebox: ~45 minutes (``--timebox-minutes``). If the
timebox expires mid-run, the script stops fetching and reports
the achieved sample honestly instead of fabricating the rest.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time

# Resolve repo root (parent of the strategies/ package dir) so this
# works both as a module and as a plain script from the repo root.
_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from strategies.markout_1m import fetch_1m as F1  # noqa: E402
from strategies.markout_1m import markout as M1  # noqa: E402
from strategies.markout_v2 import archive as ARC  # noqa: E402
from strategies.markout_v2 import markout as M  # noqa: E402
from strategies.markout_v2 import persistence as P  # noqa: E402
from strategies.markout_v2 import resilient as RES  # noqa: E402
from strategies.markout_scorer import fetch as FS  # noqa: E402
from strategies.markout_universe import fetch as FU  # noqa: E402

# Two adjacent 10-day windows ending 2026-12-09 14:00 UTC.
# Verified with `date -d` (UTC): 2026-11-19 14:00 = 1795096800,
# 2026-11-29 14:00 = 1795960800, 2026-12-09 14:00 = 1796824800.
W1_START_MS = 1795096800000  # 2026-11-19 14:00 UTC
W1_END_MS = 1795960800000    # 2026-11-29 14:00 UTC
W2_START_MS = W1_END_MS
W2_END_MS = 1796824800000    # 2026-12-09 14:00 UTC

# Archive-span replication split (1m archive starts Dec 5 03:28
# UTC, first bar T 1796441279999; midpoint of the archive span
# [1796441280000, 1796824800000) is 1796633040000 = Dec 7 08:44).
R1_START_MS = 1796441280000  # 2026-12-05 03:28 UTC
R1_END_MS = 1796633040000    # 2026-12-07 08:44 UTC
R2_START_MS = R1_END_MS
R2_END_MS = W2_END_MS        # 2026-12-09 14:00 UTC

WINDOW_LABELS = {"W1": (W1_START_MS, W1_END_MS),
                 "W2": (W2_START_MS, W2_END_MS)}
REPL_LABELS = {"R1": (R1_START_MS, R1_END_MS),
               "R2": (R2_START_MS, R2_END_MS)}

LEADERBOARD_MIN_REMAINING_S = 600  # need >= 10 min left to attempt LB
COLLECT_COINS = ("BTC", "ETH", "HYPE")
REQUERY_SLICE_MS = 24 * 3600 * 1000  # 24h slice for the variance check
REQUERY_MIN_FILLS = 50   # only re-query wallets with a non-trivial,
REQUERY_MAX_FILLS = 1900  # uncapped 24h count (cap is ~2,000)


def _load_collect_1m():
    """Import scripts/collect_1m.py (scripts/ has no __init__.py,
    so load it from its file path — never a path outside the repo)."""
    path = os.path.join(_REPO_ROOT, "scripts", "collect_1m.py")
    spec = importlib.util.spec_from_file_location(
        "markout_v2_collect_1m", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _jsonable(obj):
    """Recursively convert NaN / ±inf floats to None so
    results.json stays valid strict JSON."""
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def _fmt_bp(value) -> str:
    return f"{value:+.2f}" if value is not None else "  n/a "


def _coverage(scores: dict, horizon_s: int) -> dict:
    """Fill-count coverage of one horizon across scored wallets:
    fills with a computable markout / total fills."""
    total = sum(s["fills"] for s in scores.values())
    measured = sum(s[f"markout_{horizon_s}s_n"] for s in scores.values())
    return {"fills_total": total, "fills_measured": measured,
            "coverage": (measured / total) if total else 0.0}


def _load_prior_1m_results() -> dict:
    """Batch-59 markout_1m scores (for the zero-fill cross-check).
    Empty dict when the file is absent/unreadable."""
    path = os.path.join(_REPO_ROOT, "strategies", "markout_1m",
                        "results.json")
    try:
        with open(path) as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    out = {}
    for window in ("scores_w1", "scores_w2"):
        for label, s in (data.get(window, {}) or {}).items():
            if isinstance(s, dict):
                out[label] = max(out.get(label, 0), int(s.get("fills", 0)))
    return out


def make_60s_lookup(archive, live_cache_1m):
    """Combined 60s price lookup: local 1m archive first
    (BTC/ETH/HYPE — the only coins with archived history), live
    1m cache fallback for every other coin. Returns a callable
    ``(coin, t_ms) -> price | None`` with the same signature as
    ``CandleCache.price_at_ms``. Archive misses (t outside the
    archived span) fall through to the live cache; a coin in
    neither source returns None — never extrapolated."""
    def price_60s(coin: str, t_ms: int):
        if coin in ARC.ARCHIVE_COINS:
            price = archive.price_at_ms(coin, t_ms)
            if price is not None:
                return price
        return live_cache_1m.price_at_ms(coin, t_ms)

    return price_60s


def _probe_retention_with_retry(coin: str = "BTC",
                                attempts: int = 3) -> dict:
    """Retention probe with retries: ``api_post`` does not catch
    ``http.client.IncompleteRead`` (a transient truncation the
    endpoint throws under load — it killed this run's first
    attempt and ``collect_1m.py`` twice this morning), so retry
    here with backoff. After all attempts fail, return an
    error record instead of crashing the run — the probe is
    diagnostic; the archive state and scoring do not depend
    on it."""
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return F1.probe_retention(coin)
        except Exception as exc:  # noqa: BLE001 - retried, then recorded
            last_error = f"{type(exc).__name__}: {exc}"
            print(f"retention probe attempt {attempt}/{attempts} failed: "
                  f"{last_error}", flush=True)
            time.sleep(10 * attempt)
    return {"coin": coin, "bars": 0, "earliest_iso": None,
            "retention_days": None, "cap_hit": None,
            "error": last_error}


def run(timebox_minutes: float = 45.0, top_leaderboard: int = 80,
        collect: bool = True, write_results: bool = True) -> dict:
    started = time.monotonic()
    deadline = started + timebox_minutes * 60

    print("markout_v2 — live Hyperliquid run (batch 60)", flush=True)
    print(f"W1 {FS.ms_to_iso(W1_START_MS)} -> {FS.ms_to_iso(W1_END_MS)}",
          flush=True)
    print(f"W2 {FS.ms_to_iso(W2_START_MS)} -> {FS.ms_to_iso(W2_END_MS)}",
          flush=True)
    print(f"R1 {FS.ms_to_iso(R1_START_MS)} -> {FS.ms_to_iso(R1_END_MS)} "
          f"(replication split)", flush=True)
    print(f"R2 {FS.ms_to_iso(R2_START_MS)} -> {FS.ms_to_iso(R2_END_MS)}",
          flush=True)

    # --- 0. transport shim + retention probe + archive state ------------
    # The endpoint truncates large responses under urllib
    # (IncompleteRead); the shim routes the shared api_post calls
    # through curl instead (process-local, no shared file modified).
    patched = RES.install_shim()
    if patched:
        print(f"transport shim installed (patched: "
              f"{', '.join(patched)})", flush=True)
    retention = _probe_retention_with_retry("BTC")
    if retention.get("error"):
        print(f"retention probe FAILED after retries: "
              f"{retention['error']} (continuing; probe is diagnostic)",
              flush=True)
    else:
        print(f"retention probe BTC 1m: {retention['bars']} bars, earliest "
              f"{retention['earliest_iso']} ({retention['retention_days']}d, "
              f"cap_hit={retention['cap_hit']})", flush=True)
    archive = ARC.ArchiveLookup()
    archive_state = {}
    for coin in ARC.ARCHIVE_COINS:
        span = archive.span_ms(coin)
        cont = archive.contiguity(coin)
        archive_state[coin] = {
            "n_bars": archive.n_bars(coin),
            "first_iso": FS.ms_to_iso(span[0]) if span[0] else None,
            "last_iso": FS.ms_to_iso(span[1]) if span[1] else None,
            "n_gaps": cont["n_gaps"],
        }
        print(f"archive {coin}: {cont['n_bars']} bars "
              f"{archive_state[coin]['first_iso']} -> "
              f"{archive_state[coin]['last_iso']} "
              f"(gaps: {cont['n_gaps']})", flush=True)

    # --- 1. universe: vaults first, leaderboard only if time allows ---
    universe_info = RES.build_universe_with_retries(
        top_leaderboard=top_leaderboard)
    universe = universe_info["universe"]
    print(f"universe: {len(universe)} wallets "
          f"({len(universe_info['vaults'])} vaults + "
          f"{len(universe_info['leaderboard'])} leaderboard) "
          f"[source: {universe_info.get('leaderboard_source', 'live')}]",
          flush=True)
    if universe_info["leaderboard_error"]:
        print(f"leaderboard fetch FAILED: "
              f"{universe_info['leaderboard_error']} (vault-only run)",
              flush=True)
    wallet_data = RES.fetch_universe_fills_resilient(
        universe, W1_START_MS, W2_END_MS, deadline,
        progress=lambda label, res: print(
            f"  {label}: {len(res['fills'])} fills"
            + (f" [errors: {len(res['meta']['errors'])}]"
               if res['meta']['errors'] else "")
            + (f" [timed_out]" if res['meta']['timed_out'] else ""),
            flush=True))

    # --- 2. window splits -------------------------------------------------
    def split(window):
        lo, hi = window
        out = {}
        for label, res in wallet_data.items():
            out[label] = FS.filter_fills_window(res["fills"], lo, hi)
        return out

    w1_fills = split(WINDOW_LABELS["W1"])
    w2_fills = split(WINDOW_LABELS["W2"])
    r1_fills = split(REPL_LABELS["R1"])
    r2_fills = split(REPL_LABELS["R2"])
    coins = set()
    for fills in list(w1_fills.values()) + list(w2_fills.values()):
        coins.update(str(f.get("coin", "")) for f in fills if f.get("coin"))
    print(f"coins traded in windows: {len(coins)}", flush=True)
    for tag, d in (("W1", w1_fills), ("W2", w2_fills),
                   ("R1", r1_fills), ("R2", r2_fills)):
        print(f"fills {tag}: {sum(len(v) for v in d.values())}", flush=True)

    # --- 3. price grids ----------------------------------------------------
    # 60s: local 1m archive for BTC/ETH/HYPE, live 1m cache fallback
    # for every other coin (live retention ~Dec 6 -> now). The live
    # grids use the small-chunk cache: the shared CandleCache's
    # 4,900-bar requests (~500 KB) truncate today; 1,000-bar
    # requests (~100 KB) complete.
    cache_1m_live = RES.SmallChunkCandleCache(
        W1_START_MS - 600_000, W2_END_MS + 600_000, interval="1m")
    price_60s = make_60s_lookup(archive, cache_1m_live)

    # 300s/600s: live 5m cache (servable from ~Nov 22).
    cache_5m = RES.SmallChunkCandleCache(
        W1_START_MS - 600_000, W2_END_MS + 600_000, interval="5m")

    def price_5m(coin: str, t_ms: int):
        return cache_5m.price_at_ms(coin, t_ms)

    # Score each horizon from its own grid so the three horizons
    # are directly comparable per window. score_wallet scores all
    # three horizons from ONE lookup, so score twice (60s grid,
    # 5m grid) and merge the horizon fields.
    def score_pair(fills_by_wallet: dict) -> dict:
        s60 = M.score_wallets(fills_by_wallet, price_60s)
        s5m = M.score_wallets(fills_by_wallet, price_5m)
        merged = {}
        for label in fills_by_wallet:
            row = dict(s60[label])
            row["markout_300s_bp"] = s5m[label]["markout_300s_bp"]
            row["markout_300s_n"] = s5m[label]["markout_300s_n"]
            row["markout_600s_bp"] = s5m[label]["markout_600s_bp"]
            row["markout_600s_n"] = s5m[label]["markout_600s_n"]
            merged[label] = row
        return merged

    scores_w1 = score_pair(w1_fills)
    scores_w2 = score_pair(w2_fills)
    scores_r1 = score_pair(r1_fills)
    scores_r2 = score_pair(r2_fills)
    for name, cache in (("1m-live", cache_1m_live), ("5m", cache_5m)):
        if cache.fetch_errors:
            print(f"candle fetch errors ({name}): {cache.fetch_errors}",
                  flush=True)

    def table(scores, title):
        print(f"\n{title}", flush=True)
        print(f"{'wallet':<20} {'fills':>5} {'60s bp':>7} {'n':>5} "
              f"{'5m bp':>7} {'n':>5} {'10m bp':>7} {'n':>5} "
              f"{'net PnL $':>11} {'max DD $':>10}", flush=True)
        for label in sorted(scores):
            s = scores[label]
            print(f"{label:<20} {s['fills']:>5} "
                  f"{_fmt_bp(s['markout_60s_bp']):>7} "
                  f"{s['markout_60s_n']:>5} "
                  f"{_fmt_bp(s['markout_300s_bp']):>7} "
                  f"{s['markout_300s_n']:>5} "
                  f"{_fmt_bp(s['markout_600s_bp']):>7} "
                  f"{s['markout_600s_n']:>5} "
                  f"{s['net_pnl_usd']:>11.2f} {s['max_dd_usd']:>10.2f}",
                  flush=True)

    table(scores_w1, "W1 (2026-11-19 14:00 -> 2026-11-29 14:00 UTC)")
    table(scores_w2, "W2 (2026-11-29 14:00 -> 2026-12-09 14:00 UTC)")

    # --- 4. persistence: 10-day pair + replication split -------------------
    results_10d = P.persistence_all(scores_w1, scores_w2)
    results_repl = P.persistence_all(scores_r1, scores_r2)
    for horizon_s in M.HORIZONS_S:
        res = results_10d[horizon_s]
        print(f"\nSpearman {horizon_s}s markout W1 vs W2 (10-day): "
              f"rho={res['rho']:.3f} n={res['n']} verdict={res['verdict']}",
              flush=True)
        print(f"  coverage W1: {_coverage(scores_w1, horizon_s)}", flush=True)
        print(f"  coverage W2: {_coverage(scores_w2, horizon_s)}", flush=True)
    for horizon_s in M.HORIZONS_S:
        res = results_repl[horizon_s]
        print(f"\nSpearman {horizon_s}s markout R1 vs R2 (replication): "
              f"rho={res['rho']:.3f} n={res['n']} verdict={res['verdict']}",
              flush=True)
    print(f"\nGATE (60s replication, rho > {P.GATE_RHO}, "
          f"n >= {P.MIN_QUALIFYING_WALLETS}, target n >= 30): "
          f"{results_repl[60]['verdict']}", flush=True)

    # --- 5. userFillsByTime time-variance re-query check -------------------
    # Batch 59: same wallet + range re-queried returns different
    # counts (LB#2: 21,195 -> 0). Re-query a 24h slice twice for
    # up to 3 moderate-activity wallets and compare counts.
    slice_start = W2_END_MS - REQUERY_SLICE_MS
    slice_end = W2_END_MS
    requery: list[dict] = []
    candidates = []
    for label, address in universe:
        fills = wallet_data.get(label, {}).get("fills", [])
        n_slice = len(FS.filter_fills_window(fills, slice_start, slice_end))
        if REQUERY_MIN_FILLS <= n_slice <= REQUERY_MAX_FILLS:
            candidates.append((label, address, n_slice))
    candidates.sort(key=lambda c: c[2], reverse=True)
    for label, address, n_first in candidates[:3]:
        counts = []
        errors = []
        for _ in range(2):
            try:
                res = FU.fetch_fills_paged(address, slice_start, slice_end,
                                           deadline=time.monotonic() + 120)
                counts.append(len(res["fills"]))
            except Exception as exc:  # noqa: BLE001 - recorded
                errors.append(f"{type(exc).__name__}: {exc}")
                counts.append(None)
        row = {"label": label, "address": address,
               "slice": [FS.ms_to_iso(slice_start), FS.ms_to_iso(slice_end)],
               "count_in_main_fetch": n_first,
               "requery_counts": counts, "errors": errors,
               "stable": (len(counts) == 2 and counts[0] is not None
                          and counts[0] == counts[1] == n_first)}
        requery.append(row)
        print(f"re-query {label}: main-fetch {n_first} fills, "
              f"re-queries {counts} (stable={row['stable']})", flush=True)

    # Zero-fill cross-check vs batch 59: wallets that traded in
    # batch 59's windows but returned 0 fills here are possible
    # false negatives of the time-varying endpoint, not inactivity.
    prior = _load_prior_1m_results()
    zero_fill_suspects = []
    for label, res in wallet_data.items():
        if len(res["fills"]) == 0 and prior.get(label, 0) > 0:
            zero_fill_suspects.append(
                {"label": label, "batch59_fills": prior[label],
                 "error": res.get("error")})
    if zero_fill_suspects:
        print(f"zero-fill suspects (traded in batch 59, 0 fills now): "
              f"{len(zero_fill_suspects)}", flush=True)
        for row in zero_fill_suspects:
            print(f"  {row['label']}: batch-59 fills "
                  f"{row['batch59_fills']}, error={row['error']}", flush=True)

    # --- 6. append 1m bars to the local cache ------------------------------
    cache_appended = {}
    if collect:
        try:
            mod = _load_collect_1m()
            for coin in COLLECT_COINS:
                res = mod.collect(coin)
                cache_appended[coin] = res
                print(f"cache {coin}: +{res['appended']} bars "
                      f"({res['cached_before']} -> {res['cached_after']})",
                      flush=True)
        except Exception as exc:  # noqa: BLE001 - recorded, run stands
            cache_appended = {"error": f"{type(exc).__name__}: {exc}"}
            print(f"cache append failed: {cache_appended['error']}",
                  flush=True)

    failed = [label for label, res in wallet_data.items() if res["error"]]
    timed_out = [label for label, res in wallet_data.items()
                 if res["meta"]["timed_out"]]
    out = {
        "windows": {
            "W1": [FS.ms_to_iso(W1_START_MS), FS.ms_to_iso(W1_END_MS)],
            "W2": [FS.ms_to_iso(W2_START_MS), FS.ms_to_iso(W2_END_MS)],
            "R1": [FS.ms_to_iso(R1_START_MS), FS.ms_to_iso(R1_END_MS)],
            "R2": [FS.ms_to_iso(R2_START_MS), FS.ms_to_iso(R2_END_MS)],
        },
        "retention_probe": retention,
        "archive_state": archive_state,
        "universe": {
            "vaults": len(universe_info["vaults"]),
            "leaderboard_requested": top_leaderboard,
            "leaderboard_fetched": len(universe_info["leaderboard"]),
            "leaderboard_error": universe_info["leaderboard_error"],
            "leaderboard_source": universe_info.get(
                "leaderboard_source", "live"),
            "leaderboard_attempts": universe_info.get(
                "leaderboard_attempts", 1),
            "wallets_fetched": len(wallet_data),
            "labels": [label for label, _ in universe],
        },
        "wallets_failed": failed,
        "wallets_timed_out": timed_out,
        "total_fills_w1": sum(len(v) for v in w1_fills.values()),
        "total_fills_w2": sum(len(v) for v in w2_fills.values()),
        "total_fills_r1": sum(len(v) for v in r1_fills.values()),
        "total_fills_r2": sum(len(v) for v in r2_fills.values()),
        "coins": sorted(coins),
        "scores_w1": scores_w1,
        "scores_w2": scores_w2,
        "scores_r1": scores_r1,
        "scores_r2": scores_r2,
        "coverage_w1": {h: _coverage(scores_w1, h)
                        for h in M.HORIZONS_S},
        "coverage_w2": {h: _coverage(scores_w2, h)
                        for h in M.HORIZONS_S},
        "coverage_r1": {h: _coverage(scores_r1, h)
                        for h in M.HORIZONS_S},
        "coverage_r2": {h: _coverage(scores_r2, h)
                        for h in M.HORIZONS_S},
        "spearman_10d_60s": results_10d[60],
        "spearman_10d_300s": results_10d[300],
        "spearman_10d_600s": results_10d[600],
        "spearman_repl_60s": results_repl[60],
        "spearman_repl_300s": results_repl[300],
        "spearman_repl_600s": results_repl[600],
        "gate_verdict_60s_replication": results_repl[60]["verdict"],
        "gate_verdict_60s_10d": results_10d[60]["verdict"],
        "requeries": requery,
        "zero_fill_suspects": zero_fill_suspects,
        "candle_fetch_errors": {
            "1m_live": cache_1m_live.fetch_errors,
            "5m": cache_5m.fetch_errors,
        },
        "cache_appended": cache_appended,
        "note_10s": ("10s markouts not reported: public REST 1m candles "
                     "cannot resolve 10s."),
        "note_60s_10d": ("60s markouts have zero coverage in W1 "
                         "(1m archive starts Dec 5 03:27 UTC); the 10-day "
                         "60s persistence is INCONCLUSIVE by construction. "
                         "See the R1/R2 replication split for the 60s test."),
        "elapsed_s": round(time.monotonic() - started, 1),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    if write_results:
        with open(out_path, "w") as fh:
            json.dump(_jsonable(out), fh, indent=2, default=str)
        print(f"\nwrote {out_path}", flush=True)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timebox-minutes", type=float, default=45.0)
    parser.add_argument("--top-leaderboard", type=int, default=80)
    parser.add_argument("--no-collect", action="store_true",
                        help="skip appending 1m bars to data/candles_1m")
    parser.add_argument("--max-attempts", type=int, default=2,
                        help="live attempts; the best attempt's results "
                             "are kept (default: 2)")
    args = parser.parse_args(argv)
    candidates: list[dict] = []
    for attempt in range(1, args.max_attempts + 1):
        print(f"\n===== markout_v2 attempt {attempt}/{args.max_attempts} "
              f"=====", flush=True)
        out = run(timebox_minutes=args.timebox_minutes,
                  top_leaderboard=args.top_leaderboard,
                  collect=not args.no_collect, write_results=False)
        candidates.append(out)
        if RES.attempt_quality(out):
            print(f"attempt {attempt} clears the data-quality bar "
                  f"(leaderboard {out['universe']['leaderboard_fetched']} "
                  f"wallets, "
                  f"{out['total_fills_w1'] + out['total_fills_w2']} fills) "
                  f"— keeping it", flush=True)
            break
        print(f"attempt {attempt} does NOT clear the data-quality bar "
              f"(leaderboard {out['universe']['leaderboard_fetched']} "
              f"wallets, "
              f"{out['total_fills_w1'] + out['total_fills_w2']} fills)",
              flush=True)
        if attempt < args.max_attempts:
            print("waiting 60s before retrying...", flush=True)
            time.sleep(60)
    best = max(candidates, key=RES.attempt_score)
    best_idx = candidates.index(best) + 1
    print(f"\nkeeping attempt {best_idx} of {len(candidates)} "
          f"(leaderboard {best['universe']['leaderboard_fetched']} wallets, "
          f"{best['total_fills_w1'] + best['total_fills_w2']} fills)",
          flush=True)
    out_path = RES.results_path()
    with open(out_path, "w") as fh:
        json.dump(_jsonable(best), fh, indent=2, default=str)
    print(f"wrote {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
