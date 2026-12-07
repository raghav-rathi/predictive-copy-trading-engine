#!/usr/bin/env python3
"""Run the fade_v2 backtest (batch 58, ledger experiment #4).

Run from the repo root::

    python3 -m strategies.fade_v2.run_backtest [--cache-dir DIR]

Steps:
  1. Load the local 1h candle cache (BTC/ETH/HYPE) for the book's
     entry touch rule.
  2. Build the universe: the 15 public vault leaders (verbatim from
     ``paper_targets.json``) + the 40 worst 30-day-PnL wallets from
     the public Hyperliquid leaderboard dump (month volume
     $50k-$20M, account value >= $100). The leaderboard is a static
     JSON file, NOT an info-API endpoint.
  3. Fetch paged 5m candles (BTC/ETH/HYPE) for markouts and 1m
     candles for validation. 5m history only reaches ~17.4 days
     back (5000-bar cap), so the markout window starts at the first
     available 5m bar (2026-11-20 05:25 UTC), not at the 90-day
     window start.
  4. Fetch every wallet's fills over the 90-day screening window
     (2026-09-08 14:00 -> 2026-12-07 14:00 UTC) via time-paged
     ``userFillsByTime`` with a per-wallet call budget; cross-check
     completeness against plain ``userFills``. The live fetch is
     timeboxed (default 25 min): wallets not reached in time are
     recorded as not-attempted, never silently skipped.
  5. Screen the dual gate (bottom-decile 10min markout from 5m
     candles + net-PnL-negative) plus the >= 50 fills and
     median-hold >= 1h floors; print the screening table and the
     gate-A-alone / gate-B-alone / both counts.
  6. Validate the 5m-derived markouts against 1m-derived markouts
     at the same 10min/15min horizons on the overlap window where
     1m candles exist (last ~3.5 days): Spearman rho per horizon.
  7. Simulate the inverted-mirror fade book for eligible wallets
     over 2026-11-17 14:00 -> 2026-12-07 14:00 UTC; print the book
     PnL and the gate verdict.

This script MAY hit the network (it is a run script, not a test).
"""

import argparse
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))

from strategies.fade_loser_book import eligibility as flb
from strategies.fade_v2 import book as book_mod
from strategies.fade_v2 import eligibility as elig

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
DEFAULT_RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "results.json")


def utc(ms):
    return datetime.datetime.fromtimestamp(ms / 1000,
                                           datetime.timezone.utc).strftime(
                                               "%Y-%m-%d %H:%M")


def load_cache(path):
    with open(path) as fh:
        return json.load(fh)


def save_cache(path, data):
    with open(path, "w") as fh:
        json.dump(data, fh)


def cross_check(fills, check):
    """Every plain-userFills fill inside the window must appear in
    the paged set (matched by tid). Returns (n_in_window, n_missing).
    """
    paged_tids = {f.get("tid") for f in fills}
    in_window = [f for f in check
                 if elig.WINDOW_START_MS <= f["time"] < elig.WINDOW_END_MS]
    missing = [f for f in in_window if f.get("tid") not in paged_tids]
    return len(in_window), len(missing)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default=None,
                    help="directory to cache fetched fills / candles")
    ap.add_argument("--sleep", type=float, default=0.35,
                    help="polite sleep (s) between API calls")
    ap.add_argument("--results-out", default=DEFAULT_RESULTS,
                    help="write a JSON summary to this path")
    ap.add_argument("--fetch-timeout-min", type=float, default=25.0,
                    help="timebox (minutes) for the live wallet fetch")
    ap.add_argument("--leaderboard-n", type=int, default=elig.LB_N,
                    help="leaderboard wallets to add to the universe")
    args = ap.parse_args()

    if args.cache_dir:
        os.makedirs(args.cache_dir, exist_ok=True)

    # ---- 1. local 1h candles -------------------------------------
    candles = {}
    for coin in elig.CANDLE_COINS:
        path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
        candles[coin] = book_mod.load_candles_1h(path)
    print(f"1h candles: " + ", ".join(
        f"{c} {len(df)} bars {utc(df.index[0])} -> {utc(df.index[-1])}"
        for c, df in candles.items()))
    candle_index = book_mod.CandleIndex(candles)

    # ---- 2. universe: vaults + leaderboard ------------------------
    lb_path = (os.path.join(args.cache_dir, "leaderboard.json")
               if args.cache_dir else None)
    if lb_path and os.path.exists(lb_path):
        lb_rows = load_cache(lb_path)
    else:
        lb_rows = elig.fetch_leaderboard()
        if lb_path:
            save_cache(lb_path, lb_rows)
    print(f"leaderboard dump: {len(lb_rows)} rows")
    vault_addrs = [a for _, a in elig.VAULT_WALLETS]
    lb_wallets = elig.select_leaderboard_wallets(
        lb_rows, exclude_addresses=vault_addrs, n=args.leaderboard_n)
    universe = ([{"label": l, "address": a, "source": "vault"}
                 for l, a in elig.VAULT_WALLETS]
                + [{"label": w["label"], "address": w["address"],
                    "source": "leaderboard",
                    "month_pnl": w["month_pnl"],
                    "month_vlm": w["month_vlm"],
                    "account_value": w["account_value"]}
                   for w in lb_wallets])
    print(f"universe: {len(universe)} wallets "
          f"({len(elig.VAULT_WALLETS)} vaults + {len(lb_wallets)} "
          f"leaderboard, worst month PnL "
          f"${lb_wallets[0]['month_pnl']:,.0f} .. "
          f"${lb_wallets[-1]['month_pnl']:,.0f})")

    # ---- 3. 5m candles (markouts) + 1m candles (validation) -------
    candles5m = {}
    for coin in elig.CANDLE_COINS:
        cpath = (os.path.join(args.cache_dir, f"candles5m_{coin}.json")
                 if args.cache_dir else None)
        if cpath and os.path.exists(cpath):
            candles5m[coin] = load_cache(cpath)
        else:
            candles5m[coin] = elig.fetch_5m_candles(
                coin, elig.WINDOW_START_MS, elig.WINDOW_END_MS,
                sleep_s=args.sleep)
            if cpath:
                save_cache(cpath, candles5m[coin])
        print(f"  {coin} 5m candles: {len(candles5m[coin])}"
              + (f" {utc(candles5m[coin][0]['t'])} -> "
                 f"{utc(candles5m[coin][-1]['t'])}"
                 if candles5m[coin] else " (none)"))
    markout_start = min(c[0]["t"] for c in candles5m.values() if c)
    print(f"markout window start (first 5m bar): {utc(markout_start)} UTC")
    index5m = elig.FiveMinutePriceIndex(candles5m)

    minute_candles = {}
    for coin in elig.CANDLE_COINS:
        cpath = (os.path.join(args.cache_dir, f"candles1m_{coin}.json")
                 if args.cache_dir else None)
        if cpath and os.path.exists(cpath):
            minute_candles[coin] = load_cache(cpath)
        else:
            # 1m history is ~3.5 days; fetch the most recent 5000
            # bars and let the first bar define the window.
            minute_candles[coin] = flb.fetch_1m_candles(
                coin, elig.WINDOW_END_MS - 5000 * 60000,
                elig.WINDOW_END_MS, sleep_s=args.sleep)
            if cpath:
                save_cache(cpath, minute_candles[coin])
        print(f"  {coin} 1m candles: {len(minute_candles[coin])}"
              + (f" {utc(minute_candles[coin][0]['t'])} -> "
                 f"{utc(minute_candles[coin][-1]['t'])}"
                 if minute_candles[coin] else " (none)"))
    val_start = min(c[0]["t"] for c in minute_candles.values() if c)
    print(f"validation window start (first 1m bar): {utc(val_start)} UTC")
    index1m = flb.MinutePriceIndex(minute_candles)

    # ---- 4. fetch + screen (timeboxed) ---------------------------
    deadline = time.monotonic() + args.fetch_timeout_min * 60.0
    rows = []
    sim_raw_by_wallet = {}
    fetch_log = []
    print(f"\nScreening window: {utc(elig.WINDOW_START_MS)} -> "
          f"{utc(elig.WINDOW_END_MS)} UTC "
          f"(fetch timebox {args.fetch_timeout_min:.0f} min)")
    for w in universe:
        label, address = w["label"], w["address"]
        if time.monotonic() > deadline:
            fetch_log.append({"label": label, "address": address,
                              "status": "not_attempted",
                              "reason": "fetch timebox expired"})
            print(f"  {label}: NOT ATTEMPTED (timebox expired)")
            continue
        cache_path = (os.path.join(args.cache_dir, f"fills_{address}.json")
                      if args.cache_dir else None)
        check_path = (os.path.join(args.cache_dir,
                                   f"fills_check_{address}.json")
                      if args.cache_dir else None)
        if cache_path and os.path.exists(cache_path):
            fills = load_cache(cache_path)
            meta = {"cached": True, "chunks": None, "subdivisions": None,
                    "truncated_chunks": [], "calls": None,
                    "budget_exceeded": False}
        else:
            fills, meta = elig.fetch_fills_paged_budgeted(
                address, sleep_s=args.sleep)
            if cache_path:
                save_cache(cache_path, fills)
        if meta.get("budget_exceeded"):
            fetch_log.append({"label": label, "address": address,
                              "status": "unusable",
                              "reason": "fill-fetch call budget exceeded",
                              "calls": meta.get("calls"),
                              "n_raw_fills": len(fills)})
            print(f"  {label}: UNUSABLE (fetch budget exceeded after "
                  f"{meta.get('calls')} calls, {len(fills)} partial fills)")
            continue
        if check_path and os.path.exists(check_path):
            check = load_cache(check_path)
        elif time.monotonic() > deadline:
            check = None
        else:
            check = flb.fetch_user_fills(address, sleep_s=args.sleep)
            if check_path:
                save_cache(check_path, check)
        if check is None:
            n_check, n_missing = None, None
        else:
            n_check, n_missing = cross_check(fills, check)
        parsed = [elig.parse_fill_dir(f) for f in fills]
        parsed = [f for f in parsed
                  if elig.WINDOW_START_MS <= f["time"] < elig.WINDOW_END_MS]
        row = elig.screen_wallet_5m(label, parsed, index5m, None,
                                    markout_start)
        # 15min robustness markout on the same markout-window fills.
        mk_fills = [f for f in parsed
                    if f["time"] >= markout_start
                    and f["coin"] in elig.CANDLE_COINS]
        mk15 = flb.wallet_markout(mk_fills, index5m,
                                  horizon_ms=elig.MARKOUT_HORIZON_15M_MS)
        row["markout_15m"] = mk15["markout"]
        row["markout_15m_n_scored"] = mk15["n_scored"]
        # Validation markouts on the 1m overlap window (computed now
        # so the fills need not be kept).
        val_fills = [f for f in parsed
                     if f["time"] >= val_start
                     and f["coin"] in elig.CANDLE_COINS]
        v5_10 = flb.wallet_markout(val_fills, index5m,
                                   horizon_ms=elig.MARKOUT_HORIZON_MS)
        v1_10 = flb.wallet_markout(val_fills, index1m,
                                   horizon_ms=elig.MARKOUT_HORIZON_MS)
        v5_15 = flb.wallet_markout(val_fills, index5m,
                                   horizon_ms=elig.MARKOUT_HORIZON_15M_MS)
        v1_15 = flb.wallet_markout(val_fills, index1m,
                                   horizon_ms=elig.MARKOUT_HORIZON_15M_MS)
        row["val_5m_10min"] = v5_10["markout"]
        row["val_1m_10min"] = v1_10["markout"]
        row["val_5m_15min"] = v5_15["markout"]
        row["val_1m_15min"] = v1_15["markout"]
        row["val_n_scored"] = v1_10["n_scored"]
        row["source"] = w["source"]
        row["n_raw_fills"] = len(fills)
        row["truncated"] = bool(meta.get("truncated_chunks"))
        row["crosscheck_in_window"] = n_check
        row["crosscheck_missing"] = n_missing
        row["fetch_meta"] = meta
        rows.append(row)
        fetch_log.append({"label": label, "address": address,
                          "status": "usable", "n_raw_fills": len(fills),
                          "calls": meta.get("calls")})
        # Keep sim-window raw fills ONLY for gate-B passers: they
        # are the only wallets that can become eligible (a book
        # needs both gates), which bounds memory on hyperactive
        # leaderboard wallets.
        if row["gate_b_pnl_negative"]:
            sim_raw_by_wallet[label] = [
                f for f in fills
                if elig.SIM_START_MS <= f["time"] < elig.SIM_END_MS]
        print(f"  {label}: {len(parsed)} fills in window "
              f"(raw {len(fills)}, cross-check {n_check} in window, "
              f"{n_missing} missing)")

    rows, threshold = elig.screen_universe(rows)
    # 15min decile threshold + gate-A counts at 15min.
    scored15 = [r["markout_15m"] for r in rows
                if r["markout_15m"] is not None]
    threshold15 = flb.bottom_decile_threshold(scored15)
    for r in rows:
        r["gate_a_15m"] = (r["markout_15m"] is not None
                           and threshold15 is not None
                           and r["markout_15m"] <= threshold15)
    n_a = sum(1 for r in rows if r["gate_a_bottom_decile"])
    n_b = sum(1 for r in rows if r["gate_b_pnl_negative"])
    n_both = sum(1 for r in rows if r["eligible"])
    n_a15 = sum(1 for r in rows if r["gate_a_15m"])
    n_both15 = sum(1 for r in rows
                   if r["gate_a_15m"] and r["gate_b_pnl_negative"]
                   and r["floors_pass"])
    print(f"\nBottom-decile markout threshold (10min, 5m): "
          f"{threshold if threshold is None else f'{threshold:.6f}'} "
          f"(scored wallets: "
          f"{sum(1 for r in rows if r['markout'] is not None)}/{len(rows)})")
    print(f"Bottom-decile markout threshold (15min, 5m): "
          f"{threshold15 if threshold15 is None else f'{threshold15:.6f}'}")
    print(f"Gate counts: A alone (10min) {n_a}, A alone (15min) {n_a15}, "
          f"B alone {n_b}, BOTH {n_both} (15min: {n_both15})")

    print("\n## Screening table (90d PnL, 5m-window markouts)")
    hdr = ("| wallet | src | fills | markout 10m (5m) | markout 15m (5m) | "
           "gate A | net PnL | gate B | median hold | floors | ELIGIBLE |")
    print(hdr)
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        mk = "unscored" if r["markout"] is None else f"{r['markout']:.5f}"
        mk15 = ("unscored" if r["markout_15m"] is None
                else f"{r['markout_15m']:.5f}")
        mh = ("none" if r["median_hold_ms"] is None
              else f"{r['median_hold_ms'] / 3600000:.1f}h")
        print(f"| {r['label']} | {r['source']} | {r['n_fills']} | {mk} | "
              f"{mk15} | "
              f"{'PASS' if r['gate_a_bottom_decile'] else 'fail'} | "
              f"${r['net_pnl']:,.0f} | "
              f"{'PASS' if r['gate_b_pnl_negative'] else 'fail'} | {mh} | "
              f"{'PASS' if r['floors_pass'] else 'fail'} | "
              f"{'YES' if r['eligible'] else 'no'} |")

    eligible = [r for r in rows if r["eligible"]]
    print(f"\nEligible wallets: "
          f"{[r['label'] for r in eligible] or 'NONE'}")

    # ---- 5. markout validation (5m vs 1m, same horizons) ----------
    print(f"\n## Markout validation, 5m-derived vs 1m-derived "
          f"({utc(val_start)} -> {utc(elig.WINDOW_END_MS)} UTC)")
    val_pairs_10, val_pairs_15 = [], []
    for r in rows:
        if r["val_1m_10min"] is not None and r["val_5m_10min"] is not None:
            val_pairs_10.append((r["val_5m_10min"], r["val_1m_10min"]))
        if r["val_1m_15min"] is not None and r["val_5m_15min"] is not None:
            val_pairs_15.append((r["val_5m_15min"], r["val_1m_15min"]))
    rho10 = elig.spearman_rho([a for a, _ in val_pairs_10],
                              [b for _, b in val_pairs_10])
    rho15 = elig.spearman_rho([a for a, _ in val_pairs_15],
                              [b for _, b in val_pairs_15])
    print(f"  10min horizon: Spearman rho = "
          f"{'n/a' if rho10 is None else f'{rho10:.2f}'} "
          f"over {len(val_pairs_10)} wallets")
    print(f"  15min horizon: Spearman rho = "
          f"{'n/a' if rho15 is None else f'{rho15:.2f}'} "
          f"over {len(val_pairs_15)} wallets")
    for r in rows:
        t10 = ("unscored" if r["val_1m_10min"] is None
               else f"{r['val_1m_10min']:.5f}")
        p10 = ("unscored" if r["val_5m_10min"] is None
               else f"{r['val_5m_10min']:.5f}")
        t15 = ("unscored" if r["val_1m_15min"] is None
               else f"{r['val_1m_15min']:.5f}")
        p15 = ("unscored" if r["val_5m_15min"] is None
               else f"{r['val_5m_15min']:.5f}")
        print(f"  {r['label']}: 10m 1m={t10} 5m={p10} | "
              f"15m 1m={t15} 5m={p15} (n={r['val_n_scored']})")

    # ---- 6. fade book --------------------------------------------
    print(f"\n## Fade book ({utc(elig.SIM_START_MS)} -> "
          f"{utc(elig.SIM_END_MS)} UTC, $500/trade, maker 0.015%/side)")
    all_trades = []
    summaries = []
    for r in eligible:
        summary, trades, open_lots = book_mod.simulate_fade(
            r["label"], sim_raw_by_wallet.get(r["label"], []),
            candle_index, elig.SIM_START_MS, elig.SIM_END_MS)
        summaries.append(summary)
        all_trades.extend(trades)
        c = summary["counters"]
        print(f"  {r['label']}: {summary['n_trades']} faded trades, "
              f"net ${summary['net']:,.2f} (gross ${summary['gross']:,.2f}, "
              f"fees ${summary['fees']:,.2f}), win {summary['win_rate']:.1%}, "
              f"PF {summary['profit_factor']:.2f}, "
              f"missed entries {c['entries_missed']}/{c['entries_attempted']}, "
              f"skipped exits {c['exits_skipped_no_lot']}, "
              f"open lots {summary['open_lots']} "
              f"(unrealised ${summary['open_unrealised']:,.2f})")

    combined = book_mod.combine_summaries(summaries)
    if all_trades:
        wins = sum(t["net"] for t in all_trades if t["net"] > 0)
        losses = sum(t["net"] for t in all_trades if t["net"] <= 0)
        combined["profit_factor"] = (
            wins / abs(losses) if losses < 0 else
            (float("inf") if wins > 0 else 0.0))
        combined["win_rate"] = (
            sum(1 for t in all_trades if t["net"] > 0) / len(all_trades))
    else:
        combined["profit_factor"] = 0.0
    print(f"\nCOMBINED: n={combined['n_trades']} "
          f"win={combined['win_rate']:.1%} "
          f"net=${combined['net']:,.2f} gross=${combined['gross']:,.2f} "
          f"fees=${combined['fees']:,.2f} PF={combined['profit_factor']:.2f} "
          f"expectancy=${combined['expectancy']:,.2f}/trade "
          f"open_lots={combined['open_lots']} "
          f"open_unrealised=${combined['open_unrealised']:,.2f}")

    # ---- 7. gate verdict ------------------------------------------
    n = combined["n_trades"]
    net = combined["net"]
    if not eligible:
        verdict = ("FAIL (no wallet passed the dual gate -- no fade book "
                   "to run; see screening table)")
    elif n < 100:
        verdict = (f"INCONCLUSIVE (only {n} faded trades, gate needs "
                   f">= 100)")
    elif net > 0:
        verdict = "PASS (net-positive after fees over >= 100 trades)"
    else:
        verdict = "FAIL (net-negative after fees)"
    print(f"\nGATE VERDICT: {verdict}")

    result = {
        "screening_window": [elig.WINDOW_START_MS, elig.WINDOW_END_MS],
        "sim_window": [elig.SIM_START_MS, elig.SIM_END_MS],
        "markout_window_start_ms": markout_start,
        "markout_horizon_ms": elig.MARKOUT_HORIZON_MS,
        "markout_horizon_15m_ms": elig.MARKOUT_HORIZON_15M_MS,
        "validation_window_start_ms": val_start,
        "markout_threshold": threshold,
        "markout_threshold_15m": threshold15,
        "gate_counts": {"gate_a_10min": n_a, "gate_a_15min": n_a15,
                        "gate_b": n_b, "both": n_both,
                        "both_15min": n_both15},
        "universe": {"n_total": len(universe),
                     "n_vaults": len(elig.VAULT_WALLETS),
                     "n_leaderboard": len(lb_wallets),
                     "n_screened": len(rows),
                     "n_attempted": sum(
                         1 for f in fetch_log if f["status"] != "not_attempted"),
                     "n_usable": sum(
                         1 for f in fetch_log if f["status"] == "usable")},
        "fetch_log": fetch_log,
        "screening": [{k: v for k, v in r.items() if k != "fetch_meta"}
                      for r in rows],
        "markout_validation_spearman_10min": rho10,
        "markout_validation_spearman_15min": rho15,
        "book": combined,
        "per_wallet_book": summaries,
        "verdict": verdict,
    }
    save_cache(args.results_out, result)
    print(f"\nresults written to {args.results_out}")
    return result


if __name__ == "__main__":
    main()
