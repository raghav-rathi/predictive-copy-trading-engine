"""Run the 1m markout persistence test end to end (batch 59).

Run from the repo root::

    python3 -m strategies.markout_1m.run_markout
    python3 -m strategies.markout_1m.run_markout --timebox-minutes 25 --top-leaderboard 40

This script MAY hit the network (it is a run script, not a test):
it verifies 1m candle retention live, fetches fills for the 15
public vault wallets (plus the top-40 leaderboard wallets by
30-day volume, only if the fetch timebox allows), scores signed
markouts at 1m / 5m / 10m horizons (60s / 300s / 600s) from the
1m grid over two adjacent 36h windows that fit inside the
retained 1m range, and prints the per-wallet table plus the
Spearman persistence result. It also validates the 5m-candle
proxy against the true 1m markouts on the overlap, and appends
the run's 1m bars for BTC/ETH/HYPE to the local cache
(``scripts/collect_1m.py``). Results are written to
``results.json`` next to this file.

Windows (verified with ``date -d``, UTC):

    W1 2026-12-05 12:00 -> 2026-12-07 00:00 UTC  (36h)
    W2 2026-12-07 00:00 -> 2026-12-08 12:00 UTC  (36h)

Live-fetch timebox: ~25 minutes (``--timebox-minutes``). If the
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
from strategies.markout_1m import markout as M  # noqa: E402
from strategies.markout_1m import persistence as P  # noqa: E402
from strategies.markout_scorer import fetch as FS  # noqa: E402
from strategies.markout_universe import fetch as FU  # noqa: E402
from strategies.markout_universe import score as US  # noqa: E402

# Two adjacent 36h windows inside the retained 1m range (retention
# starts ~2026-12-05 02:59 UTC; W1 starts ~9h later so every fill's
# 1m markout price is covered; W2 ends ~2h before the run so the
# 10m horizon is covered for the last fills).
# Verified with `date -d` (UTC): 2026-12-05 12:00 = 1796472000,
# 2026-12-07 00:00 = 1796601600, 2026-12-08 12:00 = 1796731200.
W1_START_MS = 1796472000000  # 2026-12-05 12:00 UTC
W1_END_MS = 1796601600000    # 2026-12-07 00:00 UTC
W2_START_MS = W1_END_MS
W2_END_MS = 1796731200000    # 2026-12-08 12:00 UTC

WINDOW_LABELS = {"W1": (W1_START_MS, W1_END_MS), "W2": (W2_START_MS, W2_END_MS)}

LEADERBOARD_MIN_REMAINING_S = 600  # need >= 10 min left to attempt LB
COLLECT_COINS = ("BTC", "ETH", "HYPE")


def _load_collect_1m():
    """Import scripts/collect_1m.py (scripts/ has no __init__.py,
    so load it from its file path — never a path outside the repo)."""
    path = os.path.join(_REPO_ROOT, "scripts", "collect_1m.py")
    spec = importlib.util.spec_from_file_location(
        "markout_1m_collect_1m", path)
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


def run(timebox_minutes: float = 25.0, top_leaderboard: int = 40,
        collect: bool = True) -> dict:
    started = time.monotonic()
    deadline = started + timebox_minutes * 60

    print("markout_1m — live Hyperliquid run (batch 59)", flush=True)
    print(f"W1 {FS.ms_to_iso(W1_START_MS)} -> {FS.ms_to_iso(W1_END_MS)}",
          flush=True)
    print(f"W2 {FS.ms_to_iso(W2_START_MS)} -> {FS.ms_to_iso(W2_END_MS)}",
          flush=True)

    # --- 0. retention probe (verify, don't assume) ---------------------
    retention = F1.probe_retention("BTC")
    print(f"retention probe BTC 1m: {retention['bars']} bars, earliest "
          f"{retention['earliest_iso']} ({retention['retention_days']}d, "
          f"cap_hit={retention['cap_hit']})", flush=True)

    # --- 1. universe: vaults first, leaderboard only if time allows ---
    vaults = FU.load_vault_wallets()
    print(f"vaults: {len(vaults)}", flush=True)
    wallet_data = FU.fetch_universe_fills(
        vaults, W1_START_MS, W2_END_MS, deadline,
        progress=lambda label, res: print(
            f"  {label}: {len(res['fills'])} fills"
            + (f" [errors: {len(res['meta']['errors'])}]"
               if res['meta']['errors'] else "")
            + (f" [timed_out]" if res['meta']['timed_out'] else ""),
            flush=True))

    leaderboard = []
    leaderboard_error = None
    leaderboard_skipped = None
    remaining = deadline - time.monotonic()
    if remaining < LEADERBOARD_MIN_REMAINING_S:
        leaderboard_skipped = (
            f"only {remaining:.0f}s left after vault fills "
            f"(< {LEADERBOARD_MIN_REMAINING_S}s needed)")
        print(f"leaderboard skipped: {leaderboard_skipped}", flush=True)
    else:
        try:
            rows = FU.fetch_leaderboard_rows()
            vault_addresses = {addr for _, addr in vaults}
            leaderboard = FU.rank_leaderboard_wallets(
                rows, top_n=top_leaderboard,
                exclude_addresses=vault_addresses)
            print(f"leaderboard top-{top_leaderboard} by 30d volume: "
                  f"{len(leaderboard)} wallets", flush=True)
            lb_data = FU.fetch_universe_fills(
                leaderboard, W1_START_MS, W2_END_MS, deadline,
                progress=lambda label, res: print(
                    f"  {label}: {len(res['fills'])} fills"
                    + (f" [errors: {len(res['meta']['errors'])}]"
                       if res['meta']['errors'] else "")
                    + (f" [timed_out]" if res['meta']['timed_out'] else ""),
                    flush=True))
            wallet_data.update(lb_data)
        except Exception as exc:  # noqa: BLE001 - recorded, vaults run
            leaderboard_error = f"{type(exc).__name__}: {exc}"
            print(f"leaderboard failed: {leaderboard_error}", flush=True)

    # --- 2. window split + candle caches -------------------------------
    w1_fills, w2_fills = {}, {}
    coins = set()
    for label, res in wallet_data.items():
        w1 = FS.filter_fills_window(res["fills"], W1_START_MS, W1_END_MS)
        w2 = FS.filter_fills_window(res["fills"], W2_START_MS, W2_END_MS)
        w1_fills[label], w2_fills[label] = w1, w2
        coins.update(str(f.get("coin", "")) for f in w1 + w2 if f.get("coin"))
    print(f"coins traded in windows: {len(coins)} "
          f"({', '.join(sorted(coins))})", flush=True)
    print(f"fills W1: {sum(len(v) for v in w1_fills.values())}, "
          f"W2: {sum(len(v) for v in w2_fills.values())}", flush=True)

    cache_1m = F1.new_1m_cache(W1_START_MS - 600_000,
                               W2_END_MS + 600_000)
    cache_5m = F1.new_5m_cache(W1_START_MS - 600_000,
                               W2_END_MS + 600_000)
    # Candles are fetched lazily by price_at_ms during scoring, one
    # (coin, interval) range at a time — only coins that actually
    # traded are ever fetched.

    # --- 3. score (1m grid, all three horizons) ------------------------
    scores_w1 = M.score_wallets(w1_fills, cache_1m.price_at_ms)
    scores_w2 = M.score_wallets(w2_fills, cache_1m.price_at_ms)
    for name, cache in (("1m", cache_1m), ("5m", cache_5m)):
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

    table(scores_w1, "W1 (2026-12-05 12:00 -> 2026-12-07 00:00 UTC)")
    table(scores_w2, "W2 (2026-12-07 00:00 -> 2026-12-08 12:00 UTC)")

    # --- 4. persistence --------------------------------------------------
    results = P.persistence_all(scores_w1, scores_w2)
    for horizon_s in M.HORIZONS_S:
        res = results[horizon_s]
        print(f"\nSpearman {horizon_s}s markout W1 vs W2: "
              f"rho={res['rho']:.3f} n={res['n']} verdict={res['verdict']}",
              flush=True)
    print(f"\nGATE (60s, rho > {P.GATE_RHO}, "
          f"n >= {P.MIN_QUALIFYING_WALLETS}): "
          f"{results[60]['verdict']}", flush=True)

    # --- 5. proxy validation: 5m grid vs true 1m grid at 600s ----------
    combined = {label: w1_fills[label] + w2_fills[label]
                for label in w1_fills}
    proxy = {}
    for name, fills in (("combined", combined), ("W1", w1_fills),
                        ("W2", w2_fills)):
        res = US.validate_proxy(fills, cache_5m.price_at_ms,
                                cache_1m.price_at_ms, horizon_s=600)
        proxy[name] = res
        print(f"proxy 600s ({name}): wallet rho={res['rho_wallet']:.3f} "
              f"n={res['n_wallets']} wallets, fill rho={res['rho_fill']:.3f} "
              f"n={res['n_fills']} fills", flush=True)

    # --- 6. append 1m bars to the local cache ---------------------------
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
        },
        "retention_probe": retention,
        "universe": {
            "vaults": len(vaults),
            "leaderboard_requested": top_leaderboard,
            "leaderboard_fetched": len(leaderboard),
            "leaderboard_error": leaderboard_error,
            "leaderboard_skipped": leaderboard_skipped,
            "wallets_fetched": len(wallet_data),
        },
        "wallets_failed": failed,
        "wallets_timed_out": timed_out,
        "total_fills_w1": sum(len(v) for v in w1_fills.values()),
        "total_fills_w2": sum(len(v) for v in w2_fills.values()),
        "coins": sorted(coins),
        "scores_w1": scores_w1,
        "scores_w2": scores_w2,
        "spearman_60s": results[60],
        "spearman_300s": results[300],
        "spearman_600s": results[600],
        "gate_verdict": results[60]["verdict"],
        "proxy_validation_600s": proxy,
        "candle_fetch_errors": {
            "1m": cache_1m.fetch_errors,
            "5m": cache_5m.fetch_errors,
        },
        "cache_appended": cache_appended,
        "note_10s": ("10s markouts not reported: public REST 1m candles "
                     "cannot resolve 10s."),
        "elapsed_s": round(time.monotonic() - started, 1),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    with open(out_path, "w") as fh:
        json.dump(_jsonable(out), fh, indent=2, default=str)
    print(f"\nwrote {out_path}", flush=True)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timebox-minutes", type=float, default=25.0)
    parser.add_argument("--top-leaderboard", type=int, default=40)
    parser.add_argument("--no-collect", action="store_true",
                        help="skip appending 1m bars to data/candles_1m")
    args = parser.parse_args(argv)
    run(timebox_minutes=args.timebox_minutes,
        top_leaderboard=args.top_leaderboard,
        collect=not args.no_collect)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
