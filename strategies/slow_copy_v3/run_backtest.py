"""Backtest runner for slow_copy_v3 (batch 59, ledger experiment #3).

Live-fetch run (the only module in this package that touches the
network). From the repo root::

    python3 strategies/slow_copy_v3/run_backtest.py

Steps:
1. Build the 95-wallet universe: 15 public vaults from
   ``strategies/markout_universe/vault_targets.json`` + top-80
   leaderboard wallets by 30-day volume, via
   ``strategies.markout_universe.fetch.build_universe`` (live
   leaderboard file; on failure the run continues vault-only and
   records the error).
2. Fetch each wallet's fills via Hyperliquid ``userFillsByTime``
   (time-paged, 10-day chunks, subdivided when a chunk hits the
   ~2,000-fill cap, deduplicated by ``tid``) with a 25-minute
   timebox. Vaults are fetched first, then leaderboard wallets in
   rank order; wallets the timebox never reaches are recorded as
   ``not_attempted`` — never silently treated as inactive.
   Polite fetching via the markout scorer's ``api_post`` (~0.5s
   between calls, up to 3 attempts on 429 / 5xx / drops).
3. Build 5m and 1m ``CandleCache`` markout price grids (the
   scorer's caches clamp to the servable retention window: 5m back
   to ~Nov 21, 1m back to ~Dec 4).
4. Screen wallets with the v3 gates (eligibility.py): batch-58 W2
   markout ranking (10min AND 1h > 0) + fresh 10min recency check
   + dollar-drawdown gate anchored on 30-day gross volume (2%)
   + hold/count/concentration.
5. Simulate copying eligible wallets' completed BTC/ETH/HYPE round
   trips (book.py) against the local 1h candle cache and summarize
   the follower-gap ledger with the realized/unrealized split
   (gap_ledger.py).

Windows (verified with ``date -d``; 30 days, two 15-day halves):

* W1: 2026-11-08 14:00 UTC [1794146400000, 1795442400000)
* W2: 2026-11-23 14:00 UTC [1795442400000, 1796738400000)
* Full: 2026-11-08 14:00 -> 2026-12-08 14:00 UTC

Ranking input (stated exactly): ``strategies/markout_universe/
results.json`` (batch 58), ``scores_w2`` (Nov 27–Dec 7), 600s and
3600s notional-weighted markouts. Batch 57's
``markout_scorer/results.json`` covers only the 15 vaults and has
no 3600s horizon, so it cannot rank this universe.

Prints the eligibility table, the gap-ledger summary per window
and combined (realized and unrealized separately), and the gate
verdict. Also writes backtest_results.json next to this file.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.markout_scorer.fetch import CandleCache  # noqa: E402
from strategies.markout_universe.fetch import (  # noqa: E402
    build_universe,
    fetch_universe_fills,
)
from strategies.slow_copy_v3.book import (  # noqa: E402
    COINS,
    load_local_candles,
    simulate,
)
from strategies.slow_copy_v3.eligibility import (  # noqa: E402
    fill_time_ms,
    load_markout_ranking,
    screen_wallet_v3,
)
from strategies.slow_copy_v3.gap_ledger import (  # noqa: E402
    gate_verdict,
    summarize,
    summarize_window,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RANKING = REPO_ROOT / "strategies" / "markout_universe" / "results.json"

FETCH_DEADLINE_S = 25 * 60  # timebox for the live-fetch phase

W_START_MS = 1794146400000  # 2026-11-08 14:00 UTC (Sunday)
W_MID_MS = 1795442400000    # 2026-11-23 14:00 UTC (Monday)
W_END_MS = 1796738400000    # 2026-12-08 14:00 UTC (Tuesday)


def _fmt_ms(ms: int | None) -> str:
    if ms is None:
        return "-"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ranking", default=str(DEFAULT_RANKING))
    ap.add_argument("--top-leaderboard", type=int, default=80)
    args = ap.parse_args()

    t0 = time.time()
    deadline = time.monotonic() + FETCH_DEADLINE_S

    # --- 0. Universe ---------------------------------------------------------
    universe_info = build_universe(top_leaderboard=args.top_leaderboard)
    universe = universe_info["universe"]
    print(f"universe: {len(universe)} wallets "
          f"({len(universe_info['vaults'])} vaults + "
          f"{len(universe_info['leaderboard'])} leaderboard)")
    if universe_info["leaderboard_error"]:
        print(f"leaderboard fetch FAILED: "
              f"{universe_info['leaderboard_error']} (vault-only run)")
    ranking = load_markout_ranking(args.ranking)
    print(f"ranking: {len(ranking)} wallets from {args.ranking} "
          f"(batch-58 scores_w2, Nov 27-Dec 7)")
    print(f"window: {_fmt_ms(W_START_MS)} -> {_fmt_ms(W_END_MS)} "
          f"(W1 to {_fmt_ms(W_MID_MS)})")

    # --- 1. userFillsByTime --------------------------------------------------
    fetched = fetch_universe_fills(universe, W_START_MS, W_END_MS,
                                   deadline=deadline)
    fills_by_wallet: dict[str, list] = {}
    fetch_meta: dict[str, dict] = {}
    fetch_errors: dict[str, str] = {}
    not_attempted: list[str] = []
    for label, _address in universe:
        res = fetched.get(label, {})
        if res.get("error") == "not_attempted (timebox)":
            not_attempted.append(label)
            fills_by_wallet[label] = []
            fetch_meta[label] = res.get("meta", {})
            fetch_errors[label] = "not_attempted (timebox)"
            continue
        fills = [f for f in res.get("fills", []) if isinstance(f, dict)]
        fills = [f for f in fills
                 if W_START_MS <= fill_time_ms(f) < W_END_MS]
        fills.sort(key=fill_time_ms)
        fills_by_wallet[label] = fills
        fetch_meta[label] = res.get("meta", {})
        if res.get("error"):
            fetch_errors[label] = str(res["error"])
        meta = res.get("meta", {})
        print(f"  {label}: fetched {len(fills)} fills in window "
              f"(chunks={meta.get('chunks', 0)}, "
              f"subdiv={meta.get('subdivisions', 0)}, "
              f"errors={len(meta.get('errors', []))}"
              f"{', FETCH-ERROR: ' + str(res['error']) if res.get('error') else ''})")
    if not_attempted:
        print(f"not attempted (timebox): {len(not_attempted)} wallets: "
              f"{', '.join(not_attempted)}")

    # --- 2. Markout price grids ----------------------------------------------
    cache_5m = CandleCache(W_START_MS, W_END_MS + 660_000, interval="5m")
    cache_1m = CandleCache(W_START_MS, W_END_MS + 120_000, interval="1m")
    print(f"5m servable from {_fmt_ms(cache_5m.servable_start_ms)}; "
          f"1m servable from {_fmt_ms(cache_1m.servable_start_ms)}")

    # --- 3. Eligibility -------------------------------------------------------
    print("\n== Eligibility (full 30-day window) ==")
    print(f"{'wallet':<22} {'fills':>6} {'closes':>6} "
          f"{'r600bp':>7} {'r3600bp':>8} {'f600bp':>7} {'f600n':>5} "
          f"{'DD$':>10} {'DD/vol':>7} {'medHold':>7} {'topCoin':>10} {'elig':>5}")
    screened: list[dict] = []
    for label, address in universe:
        if label in not_attempted:
            continue
        fills = fills_by_wallet[label]
        res = screen_wallet_v3(label, address, fills, cache_5m,
                               cache_1m, ranking,
                               n_fetched=len(fills))
        res["fetch_error"] = fetch_errors.get(label)
        screened.append(res)
        r600 = res["rank_600s_bp"]
        r3600 = res["rank_3600s_bp"]
        f600 = res["fresh_600s_bp"]
        dd = res["max_dd_usd"]
        ratio = res["dd_ratio_gross_volume"]
        mh = res["median_hold_h"]
        print(f"{label:<22} {res['n_fills']:>6} {res['n_closes']:>6} "
              f"{(f'{r600:.1f}' if r600 is not None else '-'):>7} "
              f"{(f'{r3600:.1f}' if r3600 is not None else '-'):>8} "
              f"{(f'{f600:.1f}' if f600 is not None else '-'):>7} "
              f"{res['fresh_600s_n']:>5} "
              f"{(f'${dd:,.0f}' if dd is not None else '-'):>10} "
              f"{(f'{ratio:.2%}' if ratio is not None else '-'):>7} "
              f"{(f'{mh:.2f}h' if mh is not None else '-'):>7} "
              f"{res['top_coin'] + ' ' + f'{res['top_coin_share']:.0%}':>10} "
              f"{'YES' if res['eligible'] else 'no':>5}")
        for r in res["reasons"]:
            print(f"    fail: {r}")
        for fl in res["flags"]:
            print(f"    flag: {fl}")
        if res.get("fetch_error"):
            print(f"    fetch-error: {res['fetch_error']}")

    eligible = [r for r in screened if r["eligible"]]
    print(f"\neligible: {len(eligible)}/{len(screened)} screened "
          f"({len(not_attempted)} not attempted)")
    fetch_s = time.time() - t0
    print(f"live fetch took {fetch_s:.0f}s "
          f"(deadline {FETCH_DEADLINE_S / 60:.0f} min)")

    # --- 4. Copy simulation ----------------------------------------------------
    candles = load_local_candles(str(REPO_ROOT))
    for coin in COINS:
        df = candles[coin]
        print(f"local {coin} 1h: {len(df)} bars, "
              f"{_fmt_ms(int(df['t'].iloc[0]))} -> "
              f"{_fmt_ms(int(df['t'].iloc[-1]))}")

    all_round_trips: list[dict] = []
    out_of_scope = 0
    for res in eligible:
        for rt in res["round_trips"]:
            if rt["coin"] in COINS:
                all_round_trips.append(rt)
            else:
                out_of_scope += 1
    print(f"\neligible round trips: {len(all_round_trips)} in-scope "
          f"(BTC/ETH/HYPE), {out_of_scope} out-of-scope (other coins, "
          f"no local 1h candles — excluded, not missed)")

    trades = simulate(all_round_trips, candles, W_END_MS)
    combined = summarize(trades)
    w1 = summarize_window(trades, W_START_MS, W_MID_MS)
    w2 = summarize_window(trades, W_MID_MS, W_END_MS)

    def _show(tag: str, s: dict) -> None:
        mg = s["median_gap_usd"]
        me = s["median_leader_edge_usd"]
        share = s["median_gap_share"]
        print(f"{tag}: n={s['n']} filled={s['n_filled']} "
              f"entry-missed={s['n_entry_missed']} "
              f"exit-missed={s['n_exit_missed']} "
              f"open-lots={s['n_open_lots']}")
        print(f"  median gap ${mg if mg is None else round(mg, 2)} | "
              f"median leader edge "
              f"${me if me is None else round(me, 2)} | "
              f"median gap share "
              f"{share if share is None else f'{share:.1%}'} "
              f"(filled-only median gap "
              f"${s['median_gap_filled_only_usd']})")
        print(f"  total leader edge ${s['total_leader_edge_usd']:,.2f} | "
              f"fees ${s['total_fees_usd']:,.2f}")
        print(f"  REALIZED net ${s['realized_net_usd']:,.2f} | "
              f"UNREALIZED MTM ${s['unrealized_mtm_usd']:,.2f} | "
              f"blended (do not quote) "
              f"${s['book_net_blended_usd']:,.2f}")

    print("\n== Gap ledger ==")
    _show("W1", w1)
    _show("W2", w2)
    _show("combined", combined)

    verdict = gate_verdict(combined)
    print(f"\nGATE: {verdict['verdict']}")
    for r in verdict["reasons"]:
        print(f"  - {r}")

    # --- 5. Save results -------------------------------------------------------
    results = {
        "window_ms": [W_START_MS, W_MID_MS, W_END_MS],
        "ranking_source": str(args.ranking),
        "ranking_window": "scores_w2 (2026-11-27 to 2026-12-07)",
        "universe": {
            "n_total": len(universe),
            "n_vaults": len(universe_info["vaults"]),
            "n_leaderboard": len(universe_info["leaderboard"]),
            "leaderboard_error": universe_info["leaderboard_error"],
            "labels": [label for label, _ in universe],
        },
        "fetch_seconds": round(fetch_s, 1),
        "fetch_deadline_s": FETCH_DEADLINE_S,
        "fetch_errors": fetch_errors,
        "not_attempted": not_attempted,
        "fetch_meta": {
            label: {k: v for k, v in meta.items()}
            for label, meta in fetch_meta.items()
        },
        "eligibility": [
            {k: v for k, v in r.items() if k != "round_trips"}
            for r in screened
        ],
        "n_round_trips_in_scope": len(all_round_trips),
        "n_round_trips_out_of_scope": out_of_scope,
        "ledger_w1": w1,
        "ledger_w2": w2,
        "ledger_combined": combined,
        "gate": verdict,
        "trades": trades,
    }
    out_path = REPO_ROOT / "strategies" / "slow_copy_v3" / "backtest_results.json"
    with open(out_path, "w") as fh:
        json.dump(results, fh, indent=2, default=str)
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
