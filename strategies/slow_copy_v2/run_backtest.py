"""Backtest runner for slow_copy_v2 (batch 58, ledger experiment #3).

Live-fetch run (the only module in this package that touches the
network). From the repo root::

    python3 strategies/slow_copy_v2/run_backtest.py

Steps:
1. Read the public vault list from
   `strategies/markout_universe/vault_targets.json` (in-repo copy of
   the live paper tracker's list).
2. Fetch each wallet's fills via Hyperliquid ``userFillsByTime``
   (time-paged, 10-day chunks, subdivided when a chunk hits the
   ~2,000-fill cap, deduplicated by ``tid``). This replaces batch
   57's ``userFills`` (most recent 2,000 fills), which truncated
   early-window coverage for 13/15 wallets. Polite fetching via the
   markout scorer's ``api_post`` (~0.5s between calls, up to 3
   attempts on 429 / 5xx / drops). If ``userFillsByTime`` fails for
   a wallet, fall back once to ``userFills`` and flag it.
3. Build 5m and 1m ``CandleCache`` markout price grids (the scorer's
   caches clamp to the servable retention window: 5m back to
   ~Nov 20, 1m back to ~Dec 4).
4. Screen wallets with the v2 gates (eligibility.py): batch-57 W2
   markout ranking + fresh 10min recency check + dollar-drawdown
   gate + hold/count/concentration.
5. Simulate copying eligible wallets' completed BTC/ETH/HYPE round
   trips (book.py) against the local 1h candle cache and summarize
   the follower-gap ledger with the realized/unrealized split
   (gap_ledger.py).

Windows (verified with ``date -d``; 30 days, two 15-day halves):

* W1: 2026-11-07 14:00 UTC [1794060000000, 1795356000000)
* W2: 2026-11-22 14:00 UTC [1795356000000, 1796652000000)
* Full: 2026-11-07 14:00 -> 2026-12-07 14:00 UTC

Prints the eligibility table, the gap-ledger summary per window
and combined (realized and unrealized separately), and the gate
verdict. Also writes backtest_results.json next to this file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.markout_scorer.fetch import CandleCache, api_post  # noqa: E402
from strategies.slow_copy_v2.book import COINS, load_local_candles, simulate  # noqa: E402
from strategies.slow_copy_v2.eligibility import (  # noqa: E402
    fill_time_ms, load_markout_ranking, screen_wallet_v2,
)
from strategies.slow_copy_v2.gap_ledger import (  # noqa: E402
    gate_verdict, summarize, summarize_window,
)

INFO_TIMEOUT_S = 30
FETCH_DEADLINE_S = 25 * 60  # timebox for the live-fetch phase

W_START_MS = 1794060000000  # 2026-11-07 14:00 UTC (Saturday)
W_MID_MS = 1795356000000    # 2026-11-22 14:00 UTC (Sunday)
W_END_MS = 1796652000000    # 2026-12-07 14:00 UTC (Monday)

DEFAULT_TARGETS = os.path.join(
    os.path.dirname(__file__), "..", "markout_universe",
    "vault_targets.json")
DEFAULT_RANKING = os.path.join(
    os.path.dirname(__file__), "..", "markout_scorer", "results.json")

FILLS_CAP = 2000            # userFillsByTime returns at most ~2,000 rows
CHUNK_MS = 10 * 24 * 3600 * 1000  # 10-day chunks
MIN_CHUNK_MS = 60_000       # never subdivide below a 60s chunk
MAX_CHUNKS_PER_WALLET = 64  # per-wallet chunk budget


def _fmt_ms(ms: int | None) -> str:
    if ms is None:
        return "-"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


def _fill_key(fill: dict):
    tid = fill.get("tid")
    if tid is not None:
        return ("tid", str(tid))
    return ("raw", str(fill.get("coin", "")), str(fill.get("time", "")),
            str(fill.get("px", "")), str(fill.get("sz", "")),
            str(fill.get("dir", "")))


def fetch_fills_paged(address: str, start_ms: int, end_ms: int,
                      deadline: float | None = None) -> dict:
    """Every fill for ``address`` in [start_ms, end_ms) via
    ``userFillsByTime`` in 10-day chunks.

    Returns {"fills": [...], "meta": {...}}; fills sorted ascending
    by time, deduplicated by ``tid``. A chunk returning >= 2,000
    fills is split in half and re-fetched (recursively) so the cap
    can never silently truncate a window. Per-chunk errors are
    recorded in meta and the partial fill set is still returned.
    """
    seen: dict = {}
    meta = {"chunks": 0, "subdivisions": 0, "truncated_chunks": [],
            "errors": [], "timed_out": False}

    def _fetch_range(lo: int, hi: int) -> None:
        if meta["chunks"] >= MAX_CHUNKS_PER_WALLET:
            meta["truncated_chunks"].append((lo, hi, "chunk budget"))
            return
        if deadline is not None and time.monotonic() > deadline:
            meta["timed_out"] = True
            return
        try:
            raw = api_post({"type": "userFillsByTime", "user": address,
                            "startTime": int(lo), "endTime": int(hi)})
        except Exception as exc:  # noqa: BLE001 - recorded, range skipped
            meta["errors"].append(
                f"{_fmt_ms(lo)}-{_fmt_ms(hi)}: "
                f"{type(exc).__name__}: {exc}")
            return
        meta["chunks"] += 1
        fills = raw if isinstance(raw, list) else []
        fills = [f for f in fills if isinstance(f, dict)]
        if len(fills) >= FILLS_CAP and hi - lo > MIN_CHUNK_MS:
            meta["subdivisions"] += 1
            mid = (lo + hi) // 2
            _fetch_range(lo, mid)
            _fetch_range(mid, hi)
            return
        if len(fills) >= FILLS_CAP:
            meta["truncated_chunks"].append((lo, hi, len(fills)))
        for f in fills:
            seen[_fill_key(f)] = f

    lo = start_ms
    while lo < end_ms:
        hi = min(lo + CHUNK_MS, end_ms)
        _fetch_range(lo, hi)
        if meta["timed_out"]:
            break
        lo = hi

    fills = sorted(seen.values(), key=fill_time_ms)
    return {"fills": fills, "meta": meta}


def fetch_wallet_fills(address: str, start_ms: int, end_ms: int,
                       deadline: float | None = None) -> dict:
    """Fetch one wallet's fills over [start_ms, end_ms).

    Returns {"fills", "error", "meta", "fallback_userfills"}. If the
    time-paged fetch errors on every chunk, falls back once to plain
    ``userFills`` (most recent 2,000 fills — truncated coverage,
    flagged) so the wallet is still screened rather than dropped.
    """
    res = fetch_fills_paged(address, start_ms, end_ms, deadline)
    if res["fills"] or not res["meta"]["errors"]:
        return {"fills": res["fills"], "error": None,
                "meta": res["meta"], "fallback_userfills": False}
    # Every chunk errored — one fallback attempt via userFills.
    try:
        raw = api_post({"type": "userFills", "user": address})
        fills = [f for f in (raw if isinstance(raw, list) else [])
                 if isinstance(f, dict)]
        fills = [f for f in fills
                 if start_ms <= fill_time_ms(f) < end_ms]
        fills.sort(key=fill_time_ms)
        res["meta"]["errors"].append("fallback: userFills used")
        return {"fills": fills, "error": None,
                "meta": res["meta"], "fallback_userfills": True}
    except Exception as exc:  # noqa: BLE001 - recorded, run continues
        return {"fills": [], "error": f"{type(exc).__name__}: {exc}",
                "meta": res["meta"], "fallback_userfills": False}


def load_wallets(path: str) -> list[tuple[str, str]]:
    with open(path) as fh:
        data = json.load(fh)
    out = []
    for w in data.get("wallets", []):
        address = str(w.get("address", "") or "")
        label = str(w.get("label", "") or address)
        if address.startswith("0x") and len(address) == 42:
            out.append((label, address.lower()))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default=DEFAULT_TARGETS)
    ap.add_argument("--ranking", default=DEFAULT_RANKING)
    args = ap.parse_args()

    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", ".."))
    t0 = time.time()
    deadline = time.monotonic() + FETCH_DEADLINE_S

    wallets = load_wallets(args.targets)
    ranking = load_markout_ranking(args.ranking)
    print(f"wallets: {len(wallets)} from {args.targets}")
    print(f"ranking: {len(ranking)} wallets from {args.ranking}")
    print(f"window: {_fmt_ms(W_START_MS)} -> {_fmt_ms(W_END_MS)} "
          f"(W1 to {_fmt_ms(W_MID_MS)})")

    # --- 1. userFillsByTime --------------------------------------------------
    fills_by_wallet: dict[str, list] = {}
    fetch_meta: dict[str, dict] = {}
    fetch_failures: list[str] = []
    fallback_wallets: list[str] = []
    for label, address in wallets:
        if time.monotonic() > deadline:
            print("FETCH DEADLINE reached; stopping wallet fetch")
            fills_by_wallet[label] = []
            fetch_meta[label] = {"timed_out": True}
            fetch_failures.append(f"{label} (timebox)")
            continue
        res = fetch_wallet_fills(address, W_START_MS, W_END_MS, deadline)
        fills_by_wallet[label] = res["fills"]
        fetch_meta[label] = res["meta"]
        if res["error"]:
            print(f"FETCH FAIL {label} {address}: {res['error']}")
            fetch_failures.append(label)
        if res["fallback_userfills"]:
            fallback_wallets.append(label)
        n_in = len(res["fills"])
        print(f"  {label}: fetched {n_in} fills in window "
              f"(chunks={res['meta']['chunks']}, "
              f"subdiv={res['meta']['subdivisions']}, "
              f"errors={len(res['meta']['errors'])}"
              f"{', FALLBACK userFills' if res['fallback_userfills'] else ''})")

    # --- 2. Markout price grids ----------------------------------------------
    cache_5m = CandleCache(W_START_MS, W_END_MS + 660_000,
                           interval="5m")
    cache_1m = CandleCache(W_START_MS, W_END_MS + 120_000,
                           interval="1m")
    print(f"5m servable from {_fmt_ms(cache_5m.servable_start_ms)}; "
          f"1m servable from {_fmt_ms(cache_1m.servable_start_ms)}")

    # --- 3. Eligibility -------------------------------------------------------
    print("\n== Eligibility (full 30-day window) ==")
    print(f"{'wallet':<20} {'fills':>5} {'closes':>6} "
          f"{'r60bp':>6} {'r600bp':>7} {'f600bp':>7} {'f600n':>5} "
          f"{'DD$':>10} {'DDx':>5} {'medHold':>7} {'topCoin':>10} {'elig':>5}")
    screened: list[dict] = []
    for label, address in wallets:
        fills = fills_by_wallet[label]
        res = screen_wallet_v2(label, address, fills, cache_5m,
                               cache_1m, ranking,
                               n_fetched=len(fills))
        screened.append(res)
        r60 = res["rank_60s_bp"]
        r600 = res["rank_600s_bp"]
        f600 = res["fresh_600s_bp"]
        dd = res["max_dd_usd"]
        ratio = res["dd_ratio_median_trades"]
        mh = res["median_hold_h"]
        print(f"{label:<20} {res['n_fills']:>5} {res['n_closes']:>6} "
              f"{(f'{r60:.1f}' if r60 is not None else '-'):>6} "
              f"{(f'{r600:.1f}' if r600 is not None else '-'):>7} "
              f"{(f'{f600:.1f}' if f600 is not None else '-'):>7} "
              f"{res['fresh_600s_n']:>5} "
              f"{(f'${dd:,.0f}' if dd is not None else '-'):>10} "
              f"{(f'{ratio:.1f}x' if ratio is not None else '-'):>5} "
              f"{(f'{mh:.2f}h' if mh is not None else '-'):>7} "
              f"{res['top_coin'] + ' ' + f'{res['top_coin_share']:.0%}':>10} "
              f"{'YES' if res['eligible'] else 'no':>5}")
        for r in res["reasons"]:
            print(f"    fail: {r}")
        for fl in res["flags"]:
            print(f"    flag: {fl}")

    eligible = [r for r in screened if r["eligible"]]
    print(f"\neligible: {len(eligible)}/{len(screened)}")
    fetch_s = time.time() - t0
    print(f"live fetch took {fetch_s:.0f}s "
          f"(deadline {FETCH_DEADLINE_S / 60:.0f} min)")

    # --- 4. Copy simulation ----------------------------------------------------
    candles = load_local_candles(repo_root)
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
        "fetch_seconds": round(fetch_s, 1),
        "fetch_failures": fetch_failures,
        "fallback_userfills_wallets": fallback_wallets,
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
    out_path = os.path.join(os.path.dirname(__file__),
                            "backtest_results.json")
    with open(out_path, "w") as fh:
        json.dump(results, fh, indent=2, default=str)
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
