"""Backtest runner for slow_copy_v4 (batch 60, ledger experiment #3).

Live-fetch run (the only module in this package that touches the
network). From the repo root::

    python3 strategies/slow_copy_v4/run_backtest.py
    python3 strategies/slow_copy_v4/run_backtest.py --ranking strategies/markout_v2/results.json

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
3. Load the markout_v2 ranking (this batch's
   ``strategies/markout_v2/results.json``) and the local 1h
   candle cache (BTC/ETH/HYPE through Dec 9 13:00 UTC).
4. Screen wallets FILLS-FIRST (eligibility.py): counts, median
   hold >= 4h, expected ALO fill rate >= 15% (trade-through
   model), coin concentration, then markout_v2 ranking, then
   the dollar-drawdown gate (<= 2% of 30-day gross volume).
5. Simulate copying eligible wallets' completed BTC/ETH/HYPE
   round trips (book.py, trade-through fill model, wallet
   labels) against the local 1h candles and summarize the
   wallet-labeled follower-gap ledger with the realized /
   unrealized split and the exit-fee reconciliation
   (gap_ledger.py).

Windows (verified with ``date -d``; 30 days, two 15-day halves):

* W1: 2026-11-09 14:00 UTC [1794232800000, 1795528800000)
* W2: 2026-11-24 14:00 UTC [1795528800000, 1796824800000)
* Full: 2026-11-09 14:00 -> 2026-12-09 14:00 UTC

Ranking input (stated exactly): ``strategies/markout_v2/
results.json`` (this batch), ``scores_w1`` / ``scores_w2``
(10-day windows, 300s/600s) and ``scores_r1`` / ``scores_r2``
(archive-span replication split, 60s). The ranking overlaps
the copy window's last 20 days — in-sample for the tail, same
caveat as v3 (whose batch-58 ranking overlapped its last 10
days).

Prints the eligibility table (fill-feasibility columns first),
the gap-ledger summary per window and combined (realized and
unrealized separately), the per-wallet gap table, and the gate
verdict. Also writes results.json next to this file.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.markout_scorer.fetch import ms_to_iso  # noqa: E402
from strategies.markout_v2 import resilient as RES  # noqa: E402
from strategies.slow_copy_v4.book import (  # noqa: E402
    COINS,
    load_local_candles,
    simulate,
)
from strategies.slow_copy_v4.eligibility import (  # noqa: E402
    fill_time_ms,
    load_markout_v2_ranking,
    screen_wallet_v4,
)
from strategies.slow_copy_v4.gap_ledger import (  # noqa: E402
    gate_verdict,
    summarize,
    summarize_by_wallet,
    summarize_window,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RANKING = REPO_ROOT / "strategies" / "markout_v2" / "results.json"

FETCH_DEADLINE_S = 25 * 60  # timebox for the live-fetch phase

W_START_MS = 1794232800000  # 2026-11-09 14:00 UTC (Monday)
W_MID_MS = 1795528800000    # 2026-11-24 14:00 UTC (Tuesday)
W_END_MS = 1796824800000    # 2026-12-09 14:00 UTC (Wednesday)


def _fmt_ms(ms: int | None) -> str:
    if ms is None:
        return "-"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


def _fmt_pct(value) -> str:
    return f"{value:.1%}" if value is not None else "-"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ranking", default=str(DEFAULT_RANKING))
    ap.add_argument("--top-leaderboard", type=int, default=80)
    args = ap.parse_args()

    t0 = time.time()
    deadline = time.monotonic() + FETCH_DEADLINE_S

    # --- 0. Transport shim (the endpoint truncates large responses
    # under urllib — IncompleteRead; the shim routes the shared
    # api_post calls through curl instead, process-local, no shared
    # file modified) + universe -----------
    patched = RES.install_shim()
    if patched:
        print(f"transport shim installed (patched: "
              f"{', '.join(patched)})")
    universe_info = RES.build_universe_with_retries(
        top_leaderboard=args.top_leaderboard)
    universe = universe_info["universe"]
    print(f"universe: {len(universe)} wallets "
          f"({len(universe_info['vaults'])} vaults + "
          f"{len(universe_info['leaderboard'])} leaderboard) "
          f"[source: {universe_info.get('leaderboard_source', 'live')}]")
    if universe_info["leaderboard_error"]:
        print(f"leaderboard fetch FAILED: "
              f"{universe_info['leaderboard_error']} (vault-only run)")
    ranking = load_markout_v2_ranking(args.ranking)
    print(f"ranking: {len(ranking)} wallets from {args.ranking} "
          f"(markout_v2, this batch)")
    print(f"window: {_fmt_ms(W_START_MS)} -> {_fmt_ms(W_END_MS)} "
          f"(W1 to {_fmt_ms(W_MID_MS)})")

    # --- 1. userFillsByTime (split-on-error paging) -----------------------
    fetched = RES.fetch_universe_fills_resilient(
        universe, W_START_MS, W_END_MS, deadline=deadline)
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

    # --- 2. Local 1h candles (fill-rate estimate + copy sim) ------------------
    candles = load_local_candles(str(REPO_ROOT))
    for coin in COINS:
        df = candles[coin]
        print(f"local {coin} 1h: {len(df)} bars, "
              f"{_fmt_ms(int(df['t'].iloc[0]))} -> "
              f"{_fmt_ms(int(df['t'].iloc[-1]))}")

    # --- 3. Eligibility (fills-first) -----------------------------------------
    print("\n== Eligibility (full 30-day window, fills-first order) ==")
    print(f"{'wallet':<22} {'fills':>6} {'closes':>6} "
          f"{'medHold':>7} {'fillRate':>8} {'touchRate':>9} "
          f"{'r600W1':>7} {'r600W2':>7} {'r300W2':>7} {'r60R2':>6} "
          f"{'DD/vol':>7} {'topCoin':>10} {'elig':>5}")
    screened: list[dict] = []
    for label, address in universe:
        if label in not_attempted:
            continue
        fills = fills_by_wallet[label]
        res = screen_wallet_v4(label, address, fills, candles,
                               ranking, n_fetched=len(fills))
        res["fetch_error"] = fetch_errors.get(label)
        screened.append(res)
        fr = res["fill_rate"]
        both = fr["both_fill_rate"]
        touch = fr["touch_both_fill_rate"]
        print(f"{label:<22} {res['n_fills']:>6} {res['n_closes']:>6} "
              f"{(f'{res['median_hold_h']:.2f}h' if res['median_hold_h'] is not None else '-'):>7} "
              f"{(_fmt_pct(both) if both is not None else '-'):>8} "
              f"{(_fmt_pct(touch) if touch is not None else '-'):>9} "
              f"{(f'{res['rank_600s_w1_bp']:.1f}' if res['rank_600s_w1_bp'] is not None else '-'):>7} "
              f"{(f'{res['rank_600s_w2_bp']:.1f}' if res['rank_600s_w2_bp'] is not None else '-'):>7} "
              f"{(f'{res['rank_300s_w2_bp']:.1f}' if res['rank_300s_w2_bp'] is not None else '-'):>7} "
              f"{(f'{res['rank_60s_r2_bp']:.1f}' if res['rank_60s_r2_bp'] is not None else '-'):>6} "
              f"{(_fmt_pct(res['dd_ratio_gross_volume']) if res['dd_ratio_gross_volume'] is not None else '-'):>7} "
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
    by_wallet = summarize_by_wallet(trades)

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
        print(f"  FILLED-FRAME net ${s['filled_frame_net_usd']:,.2f} | "
              f"open-lot entry fees ${s['open_lot_entry_fees_usd']:,.2f} | "
              f"exit-fee reserve ${s['exit_fee_reserve_usd']:,.2f}")
        print(f"  REALIZED net ${s['realized_net_usd']:,.2f} | "
              f"UNREALIZED MTM ${s['unrealized_mtm_usd']:,.2f} | "
              f"blended (do not quote) "
              f"${s['book_net_blended_usd']:,.2f} | "
              f"identity holds: {s['reconciliation']['identity_holds']}")

    print("\n== Gap ledger ==")
    _show("W1", w1)
    _show("W2", w2)
    _show("combined", combined)

    print("\n== Per-wallet gap table ==")
    print(f"{'wallet':<22} {'n':>5} {'filled':>6} {'medGap$':>8} "
          f"{'gapShare':>8} {'realized$':>10} {'unrealMTM$':>10} "
          f"{'open':>4} {'exitFeeRes$':>11}")
    for wallet, s in sorted(by_wallet.items()):
        mg = s["median_gap_usd"]
        share = s["median_gap_share"]
        print(f"{wallet:<22} {s['n']:>5} {s['n_filled']:>6} "
              f"{(f'{mg:.2f}' if mg is not None else '-'):>8} "
              f"{(f'{share:.1%}' if share is not None else '-'):>8} "
              f"{s['realized_net_usd']:>10.2f} "
              f"{s['unrealized_mtm_usd']:>10.2f} "
              f"{s['n_open_lots']:>4} {s['exit_fee_reserve_usd']:>11.2f}")

    verdict = gate_verdict(combined, {"W1": w1, "W2": w2})
    print(f"\nGATE: {verdict['verdict']}")
    for r in verdict["reasons"]:
        print(f"  - {r}")

    # --- 5. Save results -------------------------------------------------------
    results = {
        "window_ms": [W_START_MS, W_MID_MS, W_END_MS],
        "ranking_source": str(args.ranking),
        "ranking_window": ("markout_v2 10-day W1/W2 + replication R1/R2, "
                           "this batch"),
        "universe": {
            "n_total": len(universe),
            "n_vaults": len(universe_info["vaults"]),
            "n_leaderboard": len(universe_info["leaderboard"]),
            "leaderboard_error": universe_info["leaderboard_error"],
            "leaderboard_source": universe_info.get(
                "leaderboard_source", "live"),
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
        "ledger_by_wallet": by_wallet,
        "gate": verdict,
        "trades": trades,
    }
    out_path = REPO_ROOT / "strategies" / "slow_copy_v4" / "results.json"
    with open(out_path, "w") as fh:
        json.dump(results, fh, indent=2, default=str)
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
