#!/usr/bin/env python3
"""Run the fade-the-loser backtest (batch 57, ledger experiment #4).

Run from the repo root::

    python3 -m strategies.fade_loser_book.run_backtest [--cache-dir DIR]

Steps:
  1. Load the local 1h candle cache (BTC/ETH/HYPE).
  2. Fetch every wallet's fills over the 90-day screening window
     (2026-09-07 -> 2026-12-06 14:00 UTC) via time-paged
     ``userFillsByTime``; cross-check completeness against plain
     ``userFills`` (most recent 2000). With --cache-dir, fills are
     cached as JSON per wallet and re-used on later runs.
  3. Screen the dual gate (bottom-decile markout + net-PnL-negative)
     plus the >= 50 fills and median-hold >= 1h floors; print the
     screening table.
  4. Validate the 1h-bar-close markout proxy against TRUE 60s
     markouts computed from live 1m candles on the recent window
     where 1m history exists (2026-12-03 02:19 UTC -> now).
  5. Simulate the inverted-mirror fade book for eligible wallets
     over 2026-11-16 14:00 -> 2026-12-06 14:00 UTC; print the book
     PnL and the gate verdict.

This script MAY hit the network (it is a run script, not a test).
"""

import argparse
import datetime
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))

from strategies.fade_loser_book import book as book_mod
from strategies.fade_loser_book import eligibility as elig

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))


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


def get_fills(label, address, cache_dir, sleep_s):
    """Paged fills + plain-userFills cross-check. Returns
    (fills, meta, check)."""
    cache_path = (os.path.join(cache_dir, f"fills_{address}.json")
                  if cache_dir else None)
    check_path = (os.path.join(cache_dir, f"fills_check_{address}.json")
                  if cache_dir else None)
    fills = meta = check = None
    if cache_path and os.path.exists(cache_path):
        fills = load_cache(cache_path)
        meta = {"cached": True, "chunks": None, "subdivisions": None,
                "truncated_chunks": []}
    else:
        fills, meta = elig.fetch_fills_paged(
            address, sleep_s=sleep_s)
        if cache_path:
            save_cache(cache_path, fills)
    if check_path and os.path.exists(check_path):
        check = load_cache(check_path)
    else:
        check = elig.fetch_user_fills(address, sleep_s=sleep_s)
        if check_path:
            save_cache(check_path, check)
    return fills, meta, check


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
    ap.add_argument("--sleep", type=float, default=0.5,
                    help="polite sleep (s) between API calls")
    ap.add_argument("--results-out", default=None,
                    help="write a JSON summary to this path")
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
    price_index = elig.BarClosePriceIndex(candles)
    candle_index = book_mod.CandleIndex(candles)

    # ---- 2. fetch + screen ---------------------------------------
    rows = []
    raw_by_wallet = {}
    print(f"\nScreening window: {utc(elig.WINDOW_START_MS)} -> "
          f"{utc(elig.WINDOW_END_MS)} UTC")
    for label, address in elig.WALLETS:
        fills, meta, check = get_fills(label, address, args.cache_dir,
                                       args.sleep)
        raw_by_wallet[label] = fills
        n_check, n_missing = cross_check(fills, check)
        parsed = [elig.parse_fill(f) for f in fills]
        parsed = [f for f in parsed
                  if elig.WINDOW_START_MS <= f["time"] < elig.WINDOW_END_MS]
        row = elig.screen_wallet(label, parsed, price_index, None)
        row["n_raw_fills"] = len(fills)
        row["truncated"] = bool(meta.get("truncated_chunks"))
        row["crosscheck_in_window"] = n_check
        row["crosscheck_missing"] = n_missing
        row["fetch_meta"] = meta
        rows.append(row)
        print(f"  {label}: {len(parsed)} fills in window "
              f"(raw {len(fills)}, cross-check {n_check} in window, "
              f"{n_missing} missing)")

    rows, threshold = elig.screen_universe(rows)
    print(f"\nBottom-decile markout threshold: "
          f"{threshold if threshold is None else f'{threshold:.6f}'} "
          f"(scored wallets: "
          f"{sum(1 for r in rows if r['markout'] is not None)}/{len(rows)})")

    print("\n## Screening table (90d, 2026-09-07 -> 2026-12-06 14:00 UTC)")
    hdr = ("| wallet | fills | markout (1h-bar-close) | n_scored | "
           "gate A decile | net PnL | gate B neg | median hold | "
           "floors | ELIGIBLE |")
    print(hdr)
    print("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        mk = "unscored" if r["markout"] is None else f"{r['markout']:.5f}"
        mh = ("none" if r["median_hold_ms"] is None
              else f"{r['median_hold_ms'] / 3600000:.1f}h")
        print(f"| {r['label']} | {r['n_fills']} | {mk} | "
              f"{r['markout_n_scored']} | "
              f"{'PASS' if r['gate_a_bottom_decile'] else 'fail'} | "
              f"${r['net_pnl']:,.0f} | "
              f"{'PASS' if r['gate_b_pnl_negative'] else 'fail'} | {mh} | "
              f"{'PASS' if r['floors_pass'] else 'fail'} | "
              f"{'YES' if r['eligible'] else 'no'} |")

    eligible = [r for r in rows if r["eligible"]]
    print(f"\nEligible wallets: "
          f"{[r['label'] for r in eligible] or 'NONE'}")

    # ---- 3. markout-proxy validation (true 60s, recent window) ---
    val_start = 1796264340000  # 2026-12-03 02:19 UTC, earliest 1m bar
    val_end = elig.WINDOW_END_MS
    print(f"\n## Markout proxy validation ({utc(val_start)} -> "
          f"{utc(val_end)} UTC)")
    print("True 60s markout from live 1m candles vs 1h-bar-close proxy "
          "on the same fills (BTC/ETH/HYPE only).")
    minute_candles = {}
    for coin in elig.CANDLE_COINS:
        cpath = (os.path.join(args.cache_dir, f"candles1m_{coin}.json")
                 if args.cache_dir else None)
        if cpath and os.path.exists(cpath):
            minute_candles[coin] = load_cache(cpath)
        else:
            minute_candles[coin] = elig.fetch_1m_candles(
                coin, val_start, val_end, sleep_s=args.sleep)
            if cpath:
                save_cache(cpath, minute_candles[coin])
        print(f"  {coin} 1m candles: {len(minute_candles[coin])}")
    minute_index = elig.MinutePriceIndex(minute_candles)
    val_rows = []
    for r in rows:
        fills = [elig.parse_fill(f) for f in raw_by_wallet[r["label"]]]
        fills = [f for f in fills
                 if val_start <= f["time"] < val_end
                 and f["coin"] in elig.CANDLE_COINS]
        true60 = elig.wallet_markout(fills, minute_index, horizon_ms=60_000)
        proxy = elig.wallet_markout(fills, price_index, horizon_ms=60_000)
        val_rows.append((r["label"], true60["markout"], proxy["markout"],
                         true60["n_scored"]))
    scored = [(l, t, p) for l, t, p, n in val_rows if t is not None]
    if len(scored) >= 3:
        s = pd.DataFrame(scored, columns=["label", "true60", "proxy"])
        rho = s["true60"].corr(s["proxy"], method="spearman")
        print(f"  Spearman rho (true 60s vs proxy rank): {rho:.2f} "
              f"over {len(s)} scored wallets")
    else:
        rho = None
        print("  too few scored wallets for a rank correlation")
    for l, t, p, n in val_rows:
        ts = "unscored" if t is None else f"{t:.5f}"
        ps = "unscored" if p is None else f"{p:.5f}"
        print(f"  {l}: true60={ts} proxy={ps} (n={n})")
    true_vals = [t for _, t, _, _ in val_rows if t is not None]
    proxy_vals = [p for _, _, p, _ in val_rows if p is not None]
    val_threshold_true = elig.bottom_decile_threshold(true_vals)
    val_threshold_proxy = elig.bottom_decile_threshold(proxy_vals)
    print(f"  bottom-decile cutoff: true60="
          f"{val_threshold_true if val_threshold_true is None else round(val_threshold_true, 5)}, "
          f"proxy="
          f"{val_threshold_proxy if val_threshold_proxy is None else round(val_threshold_proxy, 5)}")

    # ---- 4. fade book --------------------------------------------
    print(f"\n## Fade book ({utc(elig.SIM_START_MS)} -> "
          f"{utc(elig.SIM_END_MS)} UTC, $500/trade, maker 0.015%/side)")
    all_trades = []
    summaries = []
    for r in eligible:
        summary, trades, open_lots = book_mod.simulate_fade(
            r["label"], raw_by_wallet[r["label"]], candle_index,
            elig.SIM_START_MS, elig.SIM_END_MS)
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

    # ---- 5. gate verdict ------------------------------------------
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
        "markout_threshold": threshold,
        "screening": [{k: v for k, v in r.items() if k != "fetch_meta"}
                      for r in rows],
        "markout_validation_spearman": rho,
        "markout_validation": [
            {"label": l, "true60": t, "proxy": p, "n": nn}
            for l, t, p, nn in val_rows],
        "book": combined,
        "per_wallet_book": summaries,
        "verdict": verdict,
    }
    if args.results_out:
        save_cache(args.results_out, result)
        print(f"\nresults written to {args.results_out}")
    return result


if __name__ == "__main__":
    main()
