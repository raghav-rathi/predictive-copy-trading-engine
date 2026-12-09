#!/usr/bin/env python3
"""Run the fade_v4 backtest (batch 60, ledger experiment #4).

Run from the repo root::

    python3 -m strategies.fade_v4.run_backtest [--cache-dir DIR]

v4 delta vs v3: the UNIVERSE is widened to 15 vaults + top-80
leaderboard wallets by 30-day volume (95 wallets, same universe
as slow_copy_v3), and the sim window is extended one day to
2026-12-09 14:00 UTC. Everything else is unchanged from v3:

  1. Load the local 1h candle cache (BTC/ETH/HYPE) for the book's
     entry touch rule.
  2. Build the universe: the 15 public vault leaders (verbatim from
     ``strategies/markout_universe/vault_targets.json``) + the top 80
     leaderboard wallets by month volume (``vlm`` from the public
     Hyperliquid leaderboard dump -- a static JSON file, NOT an
     info-API endpoint). Volume, not PnL: PnL selects for leverage
     and luck (ledger failure taxonomy); volume predicts fill
     counts, which is what the screen needs.
  3. Fetch paged 15m candles (BTC/ETH/HYPE) for markouts. 5m candles
     CANNOT score this screen: verified live 2026-12-08, a 5m
     request over the screen window returns [] (the API serves only
     the most recent ~5,000 5m bars, ~17.4 days). 15m candles reach
     back ~52 days, so the markout window starts at the first
     available 15m bar (~2026-10-17/18) and ends exactly at the sim
     start.
  4. Fetch every wallet's fills over the 90-day screening window
     (2026-08-20 14:00 -> 2026-11-18 14:00 UTC) via time-paged
     ``userFillsByTime`` with a per-wallet call budget; cross-check
     completeness against plain ``userFills``. The live fetch is
     timeboxed (default 45 min for 95 wallets): wallets not reached
     in time are recorded as not-attempted, never silently skipped.
  5. Screen the dual gate (bottom-decile 15min markout from 15m
     candles + net-PnL-negative) plus the >= 50 fills and
     median-hold >= 1h floors; print the screening table and the
     gate-A-alone / gate-B-alone / both counts. 30min markout is the
     robustness check.
  6. Fetch sim-window fills (2026-11-18 14:00 -> 2026-12-09 14:00
     UTC) for gate-B passers only -- the sim window is AFTER the
     screen, so its fills are a separate fetch, not a slice of the
     screen fetch.
  7. Validate the 15m-derived markouts against 5m-derived markouts
     at the same 15min horizon on sim-window fills where both grids
     exist (from ~2026-11-21): Spearman rho. This is a measurement
     check only; it does not feed the gate.
  8. Simulate the CAPPED inverted-mirror fade book for eligible
     wallets over the sim window (max 50 open lots book-wide, no
     wallet over 25% of faded trades); print the book PnL, the
     ex-top-wallet net, and the gate verdict. The gate passes only
     if the book is net-positive after fees over >= 100 trades AND
     ex-top-wallet net-positive.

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
from strategies.fade_v2 import eligibility as elig2
from strategies.fade_v4 import book as book_mod
from strategies.fade_v4 import eligibility as elig
from strategies.markout_universe import fetch as mu_fetch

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
                 if elig.SCREEN_START_MS <= f["time"] < elig.SCREEN_END_MS]
    missing = [f for f in in_window if f.get("tid") not in paged_tids]
    return len(in_window), len(missing)


def call_with_retries(fn, *args, **kwargs):
    """Call ``fn`` with up to 3 attempts on ANY exception.

    The shared ``post_info`` (urllib) does not retry
    ``IncompleteRead`` — a single dropped response kills the run.
    The per-wallet fill fetch is idempotent (it just re-fetches),
    so retrying the whole call is safe. Each attempt sleeps with
    linear backoff; the final failure propagates.
    """
    last_exc = None
    for attempt in range(3):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - retry, then raise
            last_exc = exc
            time.sleep(2.0 * (attempt + 1))
    raise last_exc


def fetch_leaderboard_rows_robust():
    """Fetch the leaderboard dump, robustly.

    The dump is ~39MB and urllib intermittently drops it mid-read
    on this VM (IncompleteRead after ~34MB, 2026-12-09 — the same
    failure mode as the SOL fundingHistory fetch in carry_v4).
    curl fetches the same URL cleanly, so try curl first (3
    attempts, backoff), then fall back to the shared urllib
    fetcher in ``markout_universe``.
    """
    import subprocess

    url = mu_fetch.LEADERBOARD_URL
    last_exc = None
    for attempt in range(3):
        try:
            proc = subprocess.run(
                ["curl", "-s", "-m", "180", url],
                capture_output=True, text=True, timeout=200)
            if proc.returncode != 0:
                raise RuntimeError(
                    f"curl exited {proc.returncode}: "
                    f"{proc.stderr.strip()[:200]}")
            data = json.loads(proc.stdout)
            rows = (data.get("leaderboardRows", [])
                    if isinstance(data, dict) else [])
            rows = [r for r in rows if isinstance(r, dict)]
            if not rows:
                raise RuntimeError("leaderboard dump parsed to 0 rows")
            return rows
        except Exception as exc:  # noqa: BLE001 - retry, then fall back
            last_exc = exc
            time.sleep(2.0 * (attempt + 1))
    print(f"  curl leaderboard fetch failed ({last_exc!r}); "
          f"falling back to urllib fetcher")
    return mu_fetch.fetch_leaderboard_rows()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default=None,
                    help="directory to cache fetched fills / candles")
    ap.add_argument("--sleep", type=float, default=0.5,
                    help="polite sleep (s) between API calls")
    ap.add_argument("--results-out", default=DEFAULT_RESULTS,
                    help="write a JSON summary to this path")
    ap.add_argument("--fetch-timeout-min", type=float, default=45.0,
                    help="timebox (minutes) for the live screen fetch")
    ap.add_argument("--sim-fetch-timeout-min", type=float, default=20.0,
                    help="timebox (minutes) for the sim-window fetch")
    ap.add_argument("--leaderboard-n", type=int,
                    default=elig.LEADERBOARD_N,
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

    # ---- 2. universe: vaults + top-80 by month volume -------------
    lb_path = (os.path.join(args.cache_dir, "leaderboard.json")
               if args.cache_dir else None)
    if lb_path and os.path.exists(lb_path):
        lb_rows = load_cache(lb_path)
    else:
        lb_rows = fetch_leaderboard_rows_robust()
        if lb_path:
            save_cache(lb_path, lb_rows)
    print(f"leaderboard dump: {len(lb_rows)} rows")
    vaults = mu_fetch.load_vault_wallets()
    vault_addrs = [a for _, a in vaults]
    lb_wallets = mu_fetch.rank_leaderboard_wallets(
        lb_rows, top_n=args.leaderboard_n, period="month", metric="vlm",
        exclude_addresses=set(vault_addrs))
    # Free the ~48k-row parsed dump before the long fill fetch:
    # this VM's cell shares memory with sibling batch-60 jobs, and
    # the previous attempt died silently mid-screen (suspected
    # OOM) while holding the dump plus growing fills.
    del lb_rows
    import gc
    gc.collect()
    universe = ([{"label": l, "address": a, "source": "vault"}
                 for l, a in vaults]
                + [{"label": l, "address": a, "source": "leaderboard"}
                   for l, a in lb_wallets])
    print(f"universe: {len(universe)} wallets "
          f"({len(vaults)} vaults + {len(lb_wallets)} leaderboard "
          f"by month volume)")

    # ---- 3. 15m candles (markouts + validation) --------------------
    candles15m = {}
    for coin in elig.CANDLE_COINS:
        cpath = (os.path.join(args.cache_dir, f"candles15m_{coin}.json")
                 if args.cache_dir else None)
        if cpath and os.path.exists(cpath):
            candles15m[coin] = load_cache(cpath)
        else:
            # curl transport: the shared urllib fetcher drops the
            # ~700KB candleSnapshot replies mid-read on this VM.
            candles15m[coin] = elig.fetch_15m_candles_curl(
                coin, elig.SCREEN_START_MS, elig.SIM_END_MS,
                sleep_s=args.sleep)
            if cpath:
                save_cache(cpath, candles15m[coin])
        print(f"  {coin} 15m candles: {len(candles15m[coin])}"
              + (f" {utc(candles15m[coin][0]['t'])} -> "
                 f"{utc(candles15m[coin][-1]['t'])}"
                 if candles15m[coin] else " (none)"))
    markout_start = min(c[0]["t"] for c in candles15m.values() if c)
    print(f"markout window start (first 15m bar): {utc(markout_start)} UTC")
    index15m = elig.FifteenMinutePriceIndex(candles15m)

    # ---- 4. fetch + screen (timeboxed) ---------------------------
    deadline = time.monotonic() + args.fetch_timeout_min * 60.0
    rows = []
    gate_b_labels = []
    fetch_log = []
    print(f"\nScreening window: {utc(elig.SCREEN_START_MS)} -> "
          f"{utc(elig.SCREEN_END_MS)} UTC "
          f"(fetch timebox {args.fetch_timeout_min:.0f} min)")
    for w in universe:
        label, address = w["label"], w["address"]
        if time.monotonic() > deadline:
            fetch_log.append({"label": label, "address": address,
                              "source": w["source"],
                              "status": "not_attempted",
                              "reason": "fetch timebox expired"})
            print(f"  {label}: NOT ATTEMPTED (timebox expired)")
            continue
        cache_path = (os.path.join(args.cache_dir,
                                   f"fills_screen_{address}.json")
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
            # curl transport: the shared urllib fetcher drops the
            # ~375KB userFillsByTime replies mid-read on this VM.
            fills, meta = call_with_retries(
                elig.fetch_fills_paged_budgeted_curl,
                address, start_ms=elig.SCREEN_START_MS,
                end_ms=elig.SCREEN_END_MS, sleep_s=args.sleep)
            if cache_path:
                save_cache(cache_path, fills)
        if meta.get("budget_exceeded"):
            fetch_log.append({"label": label, "address": address,
                              "source": w["source"],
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
            check = call_with_retries(elig.fetch_user_fills_curl, address,
                                      sleep_s=args.sleep)
            if check_path:
                save_cache(check_path, check)
        if check is None:
            n_check, n_missing = None, None
        else:
            n_check, n_missing = cross_check(fills, check)
        parsed = [elig.parse_fill_dir(f) for f in fills]
        parsed = [f for f in parsed
                  if elig.SCREEN_START_MS <= f["time"] < elig.SCREEN_END_MS]
        row = elig.screen_wallet_15m(label, parsed, index15m, None,
                                     markout_start)
        # 30min robustness markout on the same markout-window fills.
        mk_fills = [f for f in parsed
                    if f["time"] >= markout_start
                    and f["coin"] in elig.CANDLE_COINS]
        mk30 = flb.wallet_markout(mk_fills, index15m,
                                  horizon_ms=elig.MARKOUT_HORIZON_30M_MS)
        row["markout_30m"] = mk30["markout"]
        row["markout_30m_n_scored"] = mk30["n_scored"]
        row["source"] = w["source"]
        row["n_raw_fills"] = len(fills)
        row["truncated"] = bool(meta.get("truncated_chunks"))
        row["crosscheck_in_window"] = n_check
        row["crosscheck_missing"] = n_missing
        row["fetch_meta"] = meta
        rows.append(row)
        fetch_log.append({"label": label, "address": address,
                          "source": w["source"],
                          "status": "usable", "n_raw_fills": len(fills),
                          "calls": meta.get("calls")})
        if row["gate_b_pnl_negative"]:
            gate_b_labels.append(label)
        print(f"  {label}: {len(parsed)} fills in window "
              f"(raw {len(fills)}, cross-check {n_check} in window, "
              f"{n_missing} missing)")

    rows, threshold = elig.screen_universe(rows)
    # 30min decile threshold + gate-A counts at 30min.
    scored30 = [r["markout_30m"] for r in rows
                if r["markout_30m"] is not None]
    threshold30 = flb.bottom_decile_threshold(scored30)
    for r in rows:
        r["gate_a_30m"] = (r["markout_30m"] is not None
                           and threshold30 is not None
                           and r["markout_30m"] <= threshold30)
    n_a = sum(1 for r in rows if r["gate_a_bottom_decile"])
    n_b = sum(1 for r in rows if r["gate_b_pnl_negative"])
    n_both = sum(1 for r in rows if r["eligible"])
    n_a30 = sum(1 for r in rows if r["gate_a_30m"])
    n_both30 = sum(1 for r in rows
                   if r["gate_a_30m"] and r["gate_b_pnl_negative"]
                   and r["floors_pass"])
    print(f"\nBottom-decile markout threshold (15min, 15m): "
          f"{threshold if threshold is None else f'{threshold:.6f}'} "
          f"(scored wallets: "
          f"{sum(1 for r in rows if r['markout'] is not None)}/{len(rows)})")
    print(f"Bottom-decile markout threshold (30min, 15m): "
          f"{threshold30 if threshold30 is None else f'{threshold30:.6f}'}")
    print(f"Gate counts: A alone (15min) {n_a}, A alone (30min) {n_a30}, "
          f"B alone {n_b}, BOTH {n_both} (30min: {n_both30})")

    print("\n## Screening table (90d PnL, 15m-window markouts)")
    hdr = ("| wallet | src | fills | markout 15m (15m) | markout 30m (15m) | "
           "gate A | net PnL | gate B | median hold | floors | ELIGIBLE |")
    print(hdr)
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        mk = "unscored" if r["markout"] is None else f"{r['markout']:.5f}"
        mk30 = ("unscored" if r["markout_30m"] is None
                else f"{r['markout_30m']:.5f}")
        mh = ("none" if r["median_hold_ms"] is None
              else f"{r['median_hold_ms'] / 3600000:.1f}h")
        print(f"| {r['label']} | {r['source']} | {r['n_fills']} | {mk} | "
              f"{mk30} | "
              f"{'PASS' if r['gate_a_bottom_decile'] else 'fail'} | "
              f"${r['net_pnl']:,.0f} | "
              f"{'PASS' if r['gate_b_pnl_negative'] else 'fail'} | {mh} | "
              f"{'PASS' if r['floors_pass'] else 'fail'} | "
              f"{'YES' if r['eligible'] else 'no'} |")

    eligible = [r for r in rows if r["eligible"]]
    print(f"\nEligible wallets: "
          f"{[r['label'] for r in eligible] or 'NONE'}")

    # ---- 5. sim-window fills for gate-B passers (separate fetch) --
    print(f"\n## Sim-window fills ({utc(elig.SIM_START_MS)} -> "
          f"{utc(elig.SIM_END_MS)} UTC) for gate-B passers")
    sim_deadline = time.monotonic() + args.sim_fetch_timeout_min * 60.0
    sim_raw_by_wallet = {}
    sim_fetch_log = []
    label_to_address = {w["label"]: w["address"] for w in universe}
    for label in gate_b_labels:
        address = label_to_address[label]
        if time.monotonic() > sim_deadline:
            sim_fetch_log.append({"label": label, "address": address,
                                  "status": "not_attempted",
                                  "reason": "sim fetch timebox expired"})
            print(f"  {label}: NOT ATTEMPTED (sim timebox expired)")
            continue
        cache_path = (os.path.join(args.cache_dir,
                                   f"fills_sim_{address}.json")
                      if args.cache_dir else None)
        if cache_path and os.path.exists(cache_path):
            sim_fills = load_cache(cache_path)
            meta = {"cached": True, "calls": None,
                    "budget_exceeded": False, "truncated_chunks": []}
        else:
            sim_fills, meta = call_with_retries(
                elig.fetch_fills_paged_budgeted_curl,
                address, start_ms=elig.SIM_START_MS,
                end_ms=elig.SIM_END_MS, sleep_s=args.sleep)
            if cache_path:
                save_cache(cache_path, sim_fills)
        if meta.get("budget_exceeded"):
            sim_fetch_log.append({"label": label, "address": address,
                                  "status": "unusable",
                                  "reason": "fill-fetch call budget exceeded",
                                  "calls": meta.get("calls"),
                                  "n_raw_fills": len(sim_fills)})
            print(f"  {label}: UNUSABLE (sim fetch budget exceeded)")
            continue
        sim_raw_by_wallet[label] = sim_fills
        sim_fetch_log.append({"label": label, "address": address,
                              "status": "usable",
                              "n_raw_fills": len(sim_fills),
                              "calls": meta.get("calls")})
        print(f"  {label}: {len(sim_fills)} sim-window fills")

    # ---- 6. markout validation (15m vs 5m, same 15min horizon) ----
    print(f"\n## Markout validation, 15m-derived vs 5m-derived "
          f"(sim window, both grids exist from ~2026-11-21)")
    candles5m = {}
    for coin in elig.CANDLE_COINS:
        cpath = (os.path.join(args.cache_dir, f"candles5m_{coin}.json")
                 if args.cache_dir else None)
        if cpath and os.path.exists(cpath):
            candles5m[coin] = load_cache(cpath)
        else:
            candles5m[coin] = elig.fetch_5m_candles_curl(
                coin, elig.SIM_START_MS, elig.SIM_END_MS,
                sleep_s=args.sleep)
            if cpath:
                save_cache(cpath, candles5m[coin])
        print(f"  {coin} 5m candles: {len(candles5m[coin])}"
              + (f" {utc(candles5m[coin][0]['t'])} -> "
                 f"{utc(candles5m[coin][-1]['t'])}"
                 if candles5m[coin] else " (none)"))
    val_start = min((c[0]["t"] for c in candles5m.values() if c),
                    default=None)
    rho15 = None
    val_rows = []
    if val_start is not None:
        # FiveMinutePriceIndex: open of the first 5m bar at/after t.
        index5m = elig2.FiveMinutePriceIndex(candles5m)
        val_pairs = []
        for label, raw in sim_raw_by_wallet.items():
            parsed = [elig.parse_fill_dir(f) for f in raw]
            parsed = [f for f in parsed
                      if f["time"] >= val_start
                      and f["coin"] in elig.CANDLE_COINS]
            m15 = flb.wallet_markout(parsed, index15m,
                                     horizon_ms=elig.MARKOUT_HORIZON_MS)
            m5 = flb.wallet_markout(parsed, index5m,
                                    horizon_ms=elig.MARKOUT_HORIZON_MS)
            val_rows.append({"label": label,
                             "markout_15m_grid": m15["markout"],
                             "markout_5m_grid": m5["markout"],
                             "n_scored": m5["n_scored"]})
            if (m15["markout"] is not None
                    and m5["markout"] is not None):
                val_pairs.append((m15["markout"], m5["markout"]))
        rho15 = elig.spearman_rho([a for a, _ in val_pairs],
                                  [b for _, b in val_pairs])
        print(f"  15min horizon: Spearman rho = "
              f"{'n/a' if rho15 is None else f'{rho15:.2f}'} "
              f"over {len(val_pairs)} wallets "
              f"(validation window from {utc(val_start)} UTC)")
        for vr in val_rows:
            a = ("unscored" if vr["markout_15m_grid"] is None
                 else f"{vr['markout_15m_grid']:.5f}")
            b = ("unscored" if vr["markout_5m_grid"] is None
                 else f"{vr['markout_5m_grid']:.5f}")
            print(f"  {vr['label']}: 15m-grid={a} 5m-grid={b} "
                  f"(n={vr['n_scored']})")
    else:
        print("  no 5m candles available -- validation skipped")

    # ---- 7. fade book (capped) ------------------------------------
    print(f"\n## Fade book ({utc(elig.SIM_START_MS)} -> "
          f"{utc(elig.SIM_END_MS)} UTC, $500/trade, maker 0.015%/side, "
          f"max {book_mod.MAX_OPEN_LOTS} open lots, max "
          f"{book_mod.MAX_WALLET_SHARE:.0%} trades/wallet)")
    # An eligible wallet whose sim-window fetch was unusable or
    # not attempted has no fills to fade: it cannot enter the book
    # (the shared engine only creates counters for wallets it sees
    # fills from — including it with [] raises KeyError). Record
    # the exclusion explicitly instead of crashing; the verdict
    # covers the runnable book, with the exclusion noted.
    excluded_no_sim = [r["label"] for r in eligible
                       if r["label"] not in sim_raw_by_wallet]
    if excluded_no_sim:
        print(f"\nEligible but NO sim fills (excluded from the book): "
              f"{excluded_no_sim}")
    book_fills = {r["label"]: sim_raw_by_wallet[r["label"]]
                  for r in eligible
                  if r["label"] in sim_raw_by_wallet}
    combined, per_wallet, all_trades, open_lots, ex_top = (
        book_mod.simulate_book(book_fills, candle_index,
                               elig.SIM_START_MS, elig.SIM_END_MS))
    for s in per_wallet:
        c = s["counters"]
        print(f"  {s['wallet']}: {s['n_trades']} faded trades, "
              f"net ${s['net']:,.2f} (gross ${s['gross']:,.2f}, "
              f"fees ${s['fees']:,.2f}), win {s['win_rate']:.1%}, "
              f"PF {s['profit_factor']:.2f}, "
              f"missed entries {c['entries_missed']}/{c['entries_attempted']}, "
              f"capped (lots) {c['entries_capped_open_lots']}, "
              f"capped (share) {c['entries_capped_wallet_share']}, "
              f"skipped exits {c['exits_skipped_no_lot']}, "
              f"open lots {s['open_lots']} "
              f"(unrealised ${s['open_unrealised']:,.2f})")
    print(f"\nCOMBINED: n={combined['n_trades']} "
          f"win={combined['win_rate']:.1%} "
          f"net=${combined['net']:,.2f} gross=${combined['gross']:,.2f} "
          f"fees=${combined['fees']:,.2f} PF={combined['profit_factor']:.2f} "
          f"expectancy=${combined['expectancy']:,.2f}/trade "
          f"open_lots={combined['open_lots']} "
          f"(peak {combined['peak_open_lots']}, cap "
          f"{combined['max_open_lots_cap']}) "
          f"open_unrealised=${combined['open_unrealised']:,.2f}")
    print(f"EX-TOP-WALLET: excluding {ex_top['wallet']} "
          f"(net ${ex_top['top_wallet_net']:,.2f} on "
          f"{ex_top['top_wallet_n_trades']} trades): "
          f"n={ex_top['n_trades']} net=${ex_top['net']:,.2f}")

    # ---- 8. gate verdict ------------------------------------------
    n = combined["n_trades"]
    net = combined["net"]
    ex_net = ex_top["net"]
    exclusion_note = ""
    if excluded_no_sim:
        exclusion_note = (f" (note: {len(excluded_no_sim)} eligible "
                          f"wallet(s) excluded for lack of sim fills: "
                          f"{', '.join(excluded_no_sim)})")
    if not eligible:
        verdict = ("FAIL (no wallet passed the dual gate -- no fade book "
                   "to run; see screening table)")
    elif n < 100:
        verdict = (f"FAIL (only {n} faded trades, gate needs >= 100)"
                   f"{exclusion_note}")
    elif net <= 0:
        verdict = f"FAIL (net-negative after fees){exclusion_note}"
    elif ex_net <= 0:
        verdict = (f"FAIL (headline net +${net:,.2f} but ex-top-wallet "
                   f"({ex_top['wallet']}) net ${ex_net:,.2f} -- "
                   f"single-wallet-driven){exclusion_note}")
    else:
        verdict = ("PASS (net-positive after fees over >= 100 trades "
                   "AND ex-top-wallet net-positive)"
                   f"{exclusion_note}")
    print(f"\nGATE VERDICT: {verdict}")

    result = {
        "screening_window": [elig.SCREEN_START_MS, elig.SCREEN_END_MS],
        "sim_window": [elig.SIM_START_MS, elig.SIM_END_MS],
        "markout_window_start_ms": markout_start,
        "markout_horizon_ms": elig.MARKOUT_HORIZON_MS,
        "markout_horizon_30m_ms": elig.MARKOUT_HORIZON_30M_MS,
        "validation_window_start_ms": val_start,
        "markout_threshold": threshold,
        "markout_threshold_30m": threshold30,
        "gate_counts": {"gate_a_15min": n_a, "gate_a_30min": n_a30,
                        "gate_b": n_b, "both": n_both,
                        "both_30min": n_both30},
        "universe": {"n_total": len(universe),
                     "n_vaults": len(vaults),
                     "n_leaderboard": len(lb_wallets),
                     "n_screened": len(rows),
                     "n_attempted": sum(
                         1 for f in fetch_log if f["status"] != "not_attempted"),
                     "n_usable": sum(
                         1 for f in fetch_log if f["status"] == "usable")},
        "fetch_log": fetch_log,
        "sim_fetch_log": sim_fetch_log,
        "screening": [{k: v for k, v in r.items() if k != "fetch_meta"}
                      for r in rows],
        "markout_validation_spearman_15min": rho15,
        "markout_validation_rows": val_rows,
        "eligible_excluded_no_sim_fills": excluded_no_sim,
        "book": combined,
        "ex_top_wallet": ex_top,
        "per_wallet_book": per_wallet,
        "verdict": verdict,
    }
    save_cache(args.results_out, result)
    print(f"\nresults written to {args.results_out}")
    return result


if __name__ == "__main__":
    main()
