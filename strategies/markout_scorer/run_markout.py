"""Run the markout scorer end to end (batch 57).

Run from the repo root::

    python3 -m strategies.markout_scorer.run_markout

or::

    python3 strategies/markout_scorer/run_markout.py

This script MAY hit the network (it is a run script, not a test):
it fetches live Hyperliquid fills for the 15 public vault wallets,
scores signed markouts at 60s (1m candles), 10min (5m candles) and
15min (15m candles) over two adjacent 10-day windows, and prints
the per-wallet table plus the Spearman persistence result. Results
are also written to ``results.json`` next to this file. Candle
retention limits what each horizon can cover — see CALIBRATION.md
and the ``candle_retention`` field in results.json.

Live-fetch timebox: ~25 minutes (``--timebox-minutes``). If the
timebox expires mid-run, the script stops fetching and reports
the achieved sample honestly instead of fabricating the rest.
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

from strategies.markout_scorer import fetch as F  # noqa: E402
from strategies.markout_scorer import markout as M  # noqa: E402
from strategies.markout_scorer import persistence as P  # noqa: E402


def _fmt_bp(value) -> str:
    return f"{value:+.2f}" if value is not None else "  n/a "


def run(timebox_minutes: float = 25.0, wallets=None) -> dict:
    started = time.monotonic()
    deadline = started + timebox_minutes * 60

    print("markout scorer — live Hyperliquid run", flush=True)
    print(f"W1 {F.ms_to_iso(F.W1_START_MS)} -> {F.ms_to_iso(F.W1_END_MS)}", flush=True)
    print(f"W2 {F.ms_to_iso(F.W2_START_MS)} -> {F.ms_to_iso(F.W2_END_MS)}", flush=True)
    print("10s markouts: NOT reported (public REST 1m candles cannot "
          "resolve 10s); see CALIBRATION.md", flush=True)

    # --- 1. fills ------------------------------------------------------
    wallet_data = {}
    for label, address in (wallets if wallets is not None else F.WALLETS):
        if time.monotonic() > deadline:
            print(f"TIMEBOX: stopped fetching fills at {label}", flush=True)
            break
        res = F.fetch_wallet_fills(address)
        wallet_data[label] = res
        status = (f"error: {res['error']}" if res["error"]
                  else f"{len(res['fills'])} fills"
                  + (" [TRUNCATED: earliest fill "
                     f"{F.ms_to_iso(res['earliest_ms'])}]" if res["truncated"]
                     else f", earliest {F.ms_to_iso(res['earliest_ms'])}"
                     if res["earliest_ms"] else ""))
        print(f"  {label}: {status}", flush=True)

    # --- 2. window split + candle cache --------------------------------
    w1_fills, w2_fills = {}, {}
    coins = set()
    for label, res in wallet_data.items():
        w1 = F.filter_fills_window(res["fills"], F.W1_START_MS, F.W1_END_MS)
        w2 = F.filter_fills_window(res["fills"], F.W2_START_MS, F.W2_END_MS)
        w1_fills[label], w2_fills[label] = w1, w2
        coins.update(str(f.get("coin", "")) for f in w1 + w2 if f.get("coin"))
    print(f"coins traded in windows: {len(coins)} "
          f"({', '.join(sorted(coins))})", flush=True)

    cache_1m = F.CandleCache(F.W1_START_MS - 600_000,
                            F.W2_END_MS + 600_000, interval="1m")
    cache_5m = F.CandleCache(F.W1_START_MS - 600_000,
                            F.W2_END_MS + 600_000, interval="5m")
    cache_15m = F.CandleCache(F.W1_START_MS - 900_000,
                             F.W2_END_MS + 900_000, interval="15m")
    price_fns = {60: cache_1m.price_at_ms,
                 600: cache_5m.price_at_ms,
                 900: cache_15m.price_at_ms}
    # Candles are fetched lazily by price_at_ms during scoring, one
    # (coin, interval) range at a time — only coins that actually
    # traded are ever fetched. The timebox below is therefore
    # checked between scoring steps, not per candle request.

    # --- 3. score -------------------------------------------------------
    scores_w1 = M.score_wallets(w1_fills, price_fns)
    scores_w2 = M.score_wallets(w2_fills, price_fns)
    for name, cache in (("1m", cache_1m), ("5m", cache_5m),
                        ("15m", cache_15m)):
        if cache.fetch_errors:
            print(f"candle fetch errors ({name}): {cache.fetch_errors}",
                  flush=True)

    def table(scores, title):
        print(f"\n{title}", flush=True)
        print(f"{'wallet':<20} {'fills':>5} {'60s bp':>7} {'n':>5} "
              f"{'10m bp':>7} {'n':>5} {'15m bp':>7} {'n':>5} "
              f"{'net PnL $':>11} {'max DD $':>10}", flush=True)
        for label in sorted(scores):
            s = scores[label]
            print(f"{label:<20} {s['fills']:>5} "
                  f"{_fmt_bp(s['markout_60s_bp']):>7} "
                  f"{s['markout_60s_n']:>5} "
                  f"{_fmt_bp(s['markout_600s_bp']):>7} "
                  f"{s['markout_600s_n']:>5} "
                  f"{_fmt_bp(s['markout_900s_bp']):>7} "
                  f"{s['markout_900s_n']:>5} "
                  f"{s['net_pnl_usd']:>11.2f} {s['max_dd_usd']:>10.2f}",
                  flush=True)

    table(scores_w1, "W1 (2026-11-16 -> 2026-11-26)")
    table(scores_w2, "W2 (2026-11-26 -> 2026-12-06)")

    # --- 4. persistence --------------------------------------------------
    results = {}
    for horizon_s in (60, 600, 900):
        res = P.persistence(scores_w1, scores_w2, horizon_s=horizon_s)
        results[horizon_s] = res
        print(f"\nSpearman {horizon_s}s markout W1 vs W2: "
              f"rho={res['rho']:.3f} n={res['n']} verdict={res['verdict']}",
              flush=True)
    print(f"\nGATE (60s, rho > {P.GATE_RHO}, n >= {P.MIN_QUALIFYING_WALLETS}): "
          f"{results[60]['verdict']}", flush=True)

    failed = [label for label, res in wallet_data.items() if res["error"]]
    truncated = [label for label, res in wallet_data.items()
                 if res["truncated"]]
    out = {
        "windows": {
            "W1": [F.ms_to_iso(F.W1_START_MS), F.ms_to_iso(F.W1_END_MS)],
            "W2": [F.ms_to_iso(F.W2_START_MS), F.ms_to_iso(F.W2_END_MS)],
        },
        "wallets_fetched": len(wallet_data),
        "wallets_failed": failed,
        "wallets_truncated": truncated,
        "total_fills_w1": sum(len(v) for v in w1_fills.values()),
        "total_fills_w2": sum(len(v) for v in w2_fills.values()),
        "coins": sorted(coins),
        "scores_w1": scores_w1,
        "scores_w2": scores_w2,
        "spearman_60s": results[60],
        "spearman_600s": results[600],
        "spearman_900s": results[900],
        "gate_verdict": results[60]["verdict"],
        "candle_fetch_errors": {
            "1m": cache_1m.fetch_errors,
            "5m": cache_5m.fetch_errors,
            "15m": cache_15m.fetch_errors,
        },
        "candle_retention": (
            "candleSnapshot serves only the most recent ~5000 candles "
            "per interval (probed 2026-12-06): 1m back to ~2026-12-03, "
            "5m back to ~2026-11-19, 15m covers the full window. "
            "60s markouts therefore have zero W1 coverage; 10min "
            "markouts use 5m candles (W1 coverage from Nov 19); 15min "
            "markouts use 15m candles (full coverage)."),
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
    args = parser.parse_args(argv)
    run(timebox_minutes=args.timebox_minutes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
