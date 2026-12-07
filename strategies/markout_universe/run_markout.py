"""Run the markout-universe persistence test end to end (batch 58).

Run from the repo root::

    python3 -m strategies.markout_universe.run_markout

or::

    python3 strategies/markout_universe/run_markout.py

This script MAY hit the network (it is a run script, not a test):
it builds the wallet universe (15 public vault leaders from
``vault_targets.json`` (in this package) + top leaderboard wallets by 30-day volume
from the public leaderboard JSON file), fetches live Hyperliquid
fills via ``userFillsByTime`` over two adjacent 10-day windows
(W1 2026-11-17 -> 2026-11-27, W2 2026-11-27 -> 2026-12-07, both
ending 14:00 UTC), scores signed notional-weighted markouts at
10min / 15min / 60min from paged 5m candles, validates the 5m-grid
markouts against 1m-grid markouts on the overlap, and prints the
per-wallet tables plus the Spearman persistence result per horizon.
Results are also written to ``results.json`` next to this file.

Live-fetch timebox: ~25 minutes (``--timebox-minutes``). If the
timebox expires mid-run, the script stops fetching and reports the
achieved sample honestly instead of fabricating the rest. The 60s
gate itself is NOT evaluated here: 1m candles reach back only
~3.5 days, so W1 has zero 60s coverage — see CALIBRATION.md.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

# Resolve repo root (parent of the strategies/ package dir) so this
# works both as a module and as a plain script from the repo root.
_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from strategies.markout_scorer import fetch as F57  # noqa: E402
from strategies.markout_scorer import persistence as P  # noqa: E402
from strategies.markout_universe import fetch as F  # noqa: E402
from strategies.markout_universe import score as S  # noqa: E402


def _fmt_bp(value) -> str:
    return f"{value:+.2f}" if value is not None else "  n/a "


def _fmt_rho(value) -> str:
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return "nan"


def run(timebox_minutes: float = 25.0,
        top_leaderboard: int = F.DEFAULT_TOP_LEADERBOARD,
        targets_path: str = F.DEFAULT_TARGETS_PATH) -> dict:
    started = time.monotonic()
    deadline = started + timebox_minutes * 60

    print("markout universe — live Hyperliquid run", flush=True)
    print(f"W1 {F.ms_to_iso(F.W1_START_MS)} -> {F.ms_to_iso(F.W1_END_MS)}",
          flush=True)
    print(f"W2 {F.ms_to_iso(F.W2_START_MS)} -> {F.ms_to_iso(F.W2_END_MS)}",
          flush=True)
    print("10s markouts: NOT reported (public REST 1m candles cannot "
          "resolve 10s); 60s gate unevaluable for W1 (1m retention "
          "~3.5 days); see CALIBRATION.md", flush=True)

    # --- 1. universe ---------------------------------------------------
    universe = F.build_universe(targets_path, top_leaderboard)
    print(f"vaults: {len(universe['vaults'])}, leaderboard wallets: "
          f"{len(universe['leaderboard'])}", flush=True)
    if universe["leaderboard_error"]:
        print(f"leaderboard fetch FAILED: {universe['leaderboard_error']} "
              f"— running vault-only", flush=True)
    print(f"universe total: {len(universe['universe'])} wallets",
          flush=True)

    # --- 2. fills ------------------------------------------------------
    def _progress(label, res):
        n = len(res["fills"])
        meta = res["meta"]
        bits = []
        if res["error"]:
            bits.append(f"error: {res['error']}")
        else:
            bits.append(f"{n} fills")
        if meta["subdivisions"]:
            bits.append(f"subdiv {meta['subdivisions']}")
        if meta["truncated_chunks"]:
            bits.append(f"TRUNCATED {len(meta['truncated_chunks'])} chunks")
        if meta["errors"]:
            bits.append(f"{len(meta['errors'])} chunk errors")
        if meta["timed_out"]:
            bits.append("TIMED OUT (partial)")
        print(f"  {label}: {'; '.join(bits)}", flush=True)

    wallet_data = F.fetch_universe_fills(
        universe["universe"], F.W1_START_MS, F.W2_END_MS,
        deadline=deadline, progress=_progress)
    attempted = [l for l, r in wallet_data.items()
                 if r["error"] != "not_attempted (timebox)"]
    failed = [l for l in attempted if wallet_data[l]["error"]]
    timed_out = [l for l in attempted if wallet_data[l]["meta"]["timed_out"]]
    truncated = [l for l in attempted
                 if wallet_data[l]["meta"]["truncated_chunks"]]
    print(f"attempted {len(attempted)} / universe {len(universe['universe'])}; "
          f"failed {len(failed)}; timed out {len(timed_out)}; "
          f"truncated {len(truncated)}", flush=True)

    # --- 3. window split + candle caches -------------------------------
    w1_fills, w2_fills = {}, {}
    coins = set()
    for label, res in wallet_data.items():
        w1 = F57.filter_fills_window(res["fills"], F.W1_START_MS, F.W1_END_MS)
        w2 = F57.filter_fills_window(res["fills"], F.W2_START_MS, F.W2_END_MS)
        w1_fills[label], w2_fills[label] = w1, w2
        coins.update(str(f.get("coin", "")) for f in w1 + w2 if f.get("coin"))
    print(f"coins traded in windows: {len(coins)}", flush=True)
    print(f"total fills W1: {sum(len(v) for v in w1_fills.values())}, "
          f"W2: {sum(len(v) for v in w2_fills.values())}", flush=True)

    cache_5m = F57.CandleCache(F.W1_START_MS - 600_000,
                               F.W2_END_MS + 3600_000, interval="5m")
    cache_1m = F57.CandleCache(F.W1_START_MS - 600_000,
                               F.W2_END_MS + 3600_000, interval="1m")
    price_5m = {h: cache_5m.price_at_ms for h in S.HORIZONS_S}
    print(f"5m candles servable from {F.ms_to_iso(cache_5m.servable_start_ms)} "
          f"(W1 starts {F.ms_to_iso(F.W1_START_MS)}); 1m candles servable "
          f"from {F.ms_to_iso(cache_1m.servable_start_ms)}", flush=True)

    # --- 4. score -------------------------------------------------------
    scores_w1 = S.score_wallets(w1_fills, price_5m)
    scores_w2 = S.score_wallets(w2_fills, price_5m)
    for name, cache in (("5m", cache_5m), ("1m", cache_1m)):
        if cache.fetch_errors:
            print(f"candle fetch errors ({name}): {cache.fetch_errors}",
                  flush=True)

    def table(scores, title):
        print(f"\n{title}", flush=True)
        print(f"{'wallet':<22} {'fills':>5} {'10m bp':>7} {'n':>5} "
              f"{'15m bp':>7} {'n':>5} {'60m bp':>7} {'n':>5} "
              f"{'net PnL $':>11} {'max DD $':>10}", flush=True)
        for label in sorted(scores):
            s = scores[label]
            print(f"{label:<22} {s['fills']:>5} "
                  f"{_fmt_bp(s['markout_600s_bp']):>7} "
                  f"{s['markout_600s_n']:>5} "
                  f"{_fmt_bp(s['markout_900s_bp']):>7} "
                  f"{s['markout_900s_n']:>5} "
                  f"{_fmt_bp(s['markout_3600s_bp']):>7} "
                  f"{s['markout_3600s_n']:>5} "
                  f"{s['net_pnl_usd']:>11.2f} {s['max_dd_usd']:>10.2f}",
                  flush=True)

    table(scores_w1, "W1 (2026-11-17 -> 2026-11-27)")
    table(scores_w2, "W2 (2026-11-27 -> 2026-12-07)")

    # --- 5. persistence --------------------------------------------------
    results = {}
    for horizon_s in S.HORIZONS_S:
        res = P.persistence(scores_w1, scores_w2, horizon_s=horizon_s)
        results[horizon_s] = res
        print(f"\nSpearman {horizon_s}s markout W1 vs W2: "
              f"rho={_fmt_rho(res['rho'])} n={res['n']} "
              f"verdict={res['verdict']}", flush=True)
    gate_verdict = results[600]["verdict"]
    print(f"\nGATE (10min, rho > {P.GATE_RHO}, "
          f"n >= {P.MIN_QUALIFYING_WALLETS}): {gate_verdict}", flush=True)
    print("60s gate: UNEVALUABLE (1m candles do not reach W1)",
          flush=True)

    # --- 6. proxy validation (5m grid vs 1m grid, W2 overlap) ---------
    proxy = {}
    for horizon_s in S.HORIZONS_S:
        val = S.validate_proxy(w2_fills, cache_5m.price_at_ms,
                               cache_1m.price_at_ms, horizon_s=horizon_s)
        proxy[horizon_s] = val
        print(f"\nProxy validation {horizon_s}s (W2 overlap): "
              f"wallet rho={_fmt_rho(val['rho_wallet'])} "
              f"n_wallets={val['n_wallets']}, fill rho="
              f"{_fmt_rho(val['rho_fill'])} n_fills={val['n_fills']}",
              flush=True)

    out = {
        "windows": {
            "W1": [F.ms_to_iso(F.W1_START_MS), F.ms_to_iso(F.W1_END_MS)],
            "W2": [F.ms_to_iso(F.W2_START_MS), F.ms_to_iso(F.W2_END_MS)],
        },
        "universe": {
            "vaults": [label for label, _ in universe["vaults"]],
            "leaderboard": [label for label, _ in universe["leaderboard"]],
            "leaderboard_error": universe["leaderboard_error"],
            "attempted": attempted,
            "not_attempted": [l for l in wallet_data
                              if l not in attempted],
            "failed": failed,
            "timed_out": timed_out,
            "truncated": truncated,
        },
        "total_fills_w1": sum(len(v) for v in w1_fills.values()),
        "total_fills_w2": sum(len(v) for v in w2_fills.values()),
        "coins": sorted(coins),
        "scores_w1": scores_w1,
        "scores_w2": scores_w2,
        "spearman_600s": results[600],
        "spearman_900s": results[900],
        "spearman_3600s": results[3600],
        "gate_verdict": gate_verdict,
        "gate_note": ("Gate applied at the 10min horizon (closest "
                      "evaluable horizon to Zhai's 60s); the 60s gate "
                      "itself is unevaluable — 1m candles do not reach W1."),
        "proxy_validation_w2": {
            str(h): proxy[h] for h in S.HORIZONS_S
        },
        "candle_fetch_errors": {
            "5m": cache_5m.fetch_errors,
            "1m": cache_1m.fetch_errors,
        },
        "candle_retention": (
            "candleSnapshot serves only the most recent ~5000 candles "
            "per interval (probed 2026-12-06): 1m back to ~2026-12-04, "
            "5m back to ~2026-11-20, 15m covers the full window. "
            "5m-grid markouts therefore have partial W1 coverage "
            "(from ~Nov 20); 1m-grid validation covers only the W2 "
            "overlap."),
        "note_10s": ("10s markouts not reported: public REST 1m candles "
                     "cannot resolve 10s."),
        "elapsed_s": round(time.monotonic() - started, 1),
    }
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results.json")
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print(f"\nwrote {out_path}", flush=True)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timebox-minutes", type=float, default=25.0)
    parser.add_argument("--top-leaderboard", type=int,
                        default=F.DEFAULT_TOP_LEADERBOARD)
    parser.add_argument("--targets-path", type=str,
                        default=F.DEFAULT_TARGETS_PATH)
    args = parser.parse_args(argv)
    run(timebox_minutes=args.timebox_minutes,
        top_leaderboard=args.top_leaderboard,
        targets_path=args.targets_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
