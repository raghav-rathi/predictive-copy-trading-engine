"""Backtest runner for slow_copy_book (batch 57, ledger experiment #3).

Live-fetch run (the only module in this package that touches the
network). From the repo root::

    python3 strategies/slow_copy_book/run_backtest.py

Steps:
1. Read the public vault list from
   /home/hatch/workspace/copy-trading/paper_targets.json (read-only).
2. Fetch each wallet's fills via Hyperliquid ``userFills``
   (most recent 2,000 fills — documented API cap; early-window
   coverage is truncated for wallets above the cap). Polite
   fetching: ~0.5s between calls, up to 3 attempts on
   429 / 5xx / RemoteDisconnected, then the failure is recorded
   and the run continues.
3. Fetch 1m candles (``candleSnapshot``, chunked at 5,000 bars)
   for every coin that appears in the fills, as the markout price
   source.
4. Screen wallets (eligibility.py) over the full 20-day window.
5. Simulate copying eligible wallets' completed BTC/ETH/HYPE
   round trips (book.py) against the local 1h candle cache and
   summarize the follower-gap ledger (gap_ledger.py).

Windows (verified with ``date -d``; do NOT copy the sibling
markout_scorer's constants — its W1/W2 ms values land on
2026-10-24 / 2026-11-13, not the stated window):

* W1: 2026-11-16 14:00 UTC [1794837600000, 1795701600000)
* W2: 2026-11-26 14:00 UTC [1795701600000, 1796565600000)

Prints the eligibility table, the gap-ledger summary per window
and combined, book PnL, and the gate verdict. Also writes
backtest_results.json next to this file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from strategies.slow_copy_book.book import (  # noqa: E402
    COINS, load_local_candles, simulate,
)
from strategies.slow_copy_book.eligibility import (  # noqa: E402
    CandleLookup, fill_time_ms, screen_wallet,
)
from strategies.slow_copy_book.gap_ledger import (  # noqa: E402
    gate_verdict, summarize, summarize_window,
)

INFO_URL = "https://api.hyperliquid.xyz/info"
HTTP_TIMEOUT = 30
PACE_S = 0.5
MAX_ATTEMPTS = 3
USER_FILLS_CAP = 2000
CANDLE_CHUNK_BARS = 5000  # candleSnapshot max per call
FETCH_DEADLINE_S = 25 * 60  # timebox for the live-fetch phase

W_START_MS = 1794837600000  # 2026-11-16 14:00 UTC
W_MID_MS = 1795701600000    # 2026-11-26 14:00 UTC
W_END_MS = 1796565600000    # 2026-12-06 14:00 UTC

DEFAULT_TARGETS = "/home/hatch/workspace/copy-trading/paper_targets.json"


def _fmt_ms(ms: int | None) -> str:
    if ms is None:
        return "-"
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )


def _post(payload: dict, deadline: float) -> object:
    """POST to the Hyperliquid info endpoint with retries."""
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        INFO_URL, data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    last_err: Exception | None = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 500, 502, 503, 504) and attempt < MAX_ATTEMPTS - 1:
                time.sleep(min(2 ** attempt * 2, 30))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
            if attempt < MAX_ATTEMPTS - 1 and time.time() < deadline:
                time.sleep(min(2 ** attempt * 2, 15))
                continue
            raise
    raise RuntimeError(f"info request failed {payload.get('type')}: {last_err}")


def fetch_user_fills(address: str, deadline: float) -> list:
    out = _post({"type": "userFills", "user": address}, deadline)
    return out if isinstance(out, list) else []


def fetch_1m_candles(coin: str, start_ms: int, end_ms: int,
                     deadline: float) -> list[tuple[int, float]]:
    """1m candles for ``coin`` over [start_ms, end_ms), chunked."""
    rows: list[tuple[int, float]] = []
    chunk_ms = CANDLE_CHUNK_BARS * 60_000
    cur = start_ms
    while cur < end_ms:
        if time.time() > deadline:
            break
        chunk_end = min(cur + chunk_ms, end_ms)
        out = _post({"type": "candleSnapshot", "req": {
            "coin": coin, "interval": "1m",
            "startTime": cur, "endTime": chunk_end}}, deadline)
        if isinstance(out, list):
            for c in out:
                try:
                    rows.append((int(c["t"]), float(c["c"])))
                except (KeyError, TypeError, ValueError):
                    continue
        time.sleep(PACE_S)
        cur = chunk_end
    # Dedupe by start time, keep first, sort.
    seen: dict[int, float] = {}
    for t, c in rows:
        seen.setdefault(t, c)
    return sorted(seen.items())


def load_wallets(path: str) -> list[tuple[str, str]]:
    with open(path) as fh:
        data = json.load(fh)
    return [(w["label"], w["address"]) for w in data["wallets"]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", default=DEFAULT_TARGETS)
    args = ap.parse_args()

    repo_root = os.path.join(os.path.dirname(__file__), "..", "..")
    repo_root = os.path.abspath(repo_root)
    t0 = time.time()
    deadline = t0 + FETCH_DEADLINE_S

    wallets = load_wallets(args.targets)
    print(f"wallets: {len(wallets)} from {args.targets}")
    print(f"window: {_fmt_ms(W_START_MS)} -> {_fmt_ms(W_END_MS)} "
          f"(W1 to {_fmt_ms(W_MID_MS)})")

    # --- 1. userFills -----------------------------------------------------
    fills_by_wallet: dict[str, list] = {}
    fetch_failures: list[str] = []
    for label, address in wallets:
        try:
            fills = fetch_user_fills(address, deadline)
        except Exception as e:  # noqa: BLE001 - record and continue
            print(f"FETCH FAIL {label} {address}: {e}")
            fetch_failures.append(label)
            fills = []
        fills_by_wallet[label] = fills
        n_in = sum(1 for f in fills
                   if W_START_MS <= fill_time_ms(f) < W_END_MS)
        print(f"  {label}: fetched {len(fills)} fills, {n_in} in window")
        time.sleep(PACE_S)

    # --- 2. 1m candles for markouts ---------------------------------------
    coins: set[str] = set()
    for fills in fills_by_wallet.values():
        for f in fills:
            if W_START_MS <= fill_time_ms(f) < W_END_MS:
                coins.add(str(f.get("coin", "") or ""))
    coins.discard("")
    print(f"coins in window fills: {sorted(coins)}")
    lookup_candles: dict[str, list[tuple[int, float]]] = {}
    candle_failures: list[str] = []
    for coin in sorted(coins):
        if time.time() > deadline:
            print("FETCH DEADLINE reached; stopping 1m candle fetch")
            candle_failures.append(f"{coin} (deadline)")
            continue
        try:
            rows = fetch_1m_candles(coin, W_START_MS - 120_000,
                                    W_END_MS + 660_000, deadline)
        except Exception as e:  # noqa: BLE001 - record and continue
            print(f"CANDLE FAIL {coin}: {e}")
            candle_failures.append(coin)
            rows = []
        lookup_candles[coin] = rows
        print(f"  1m {coin}: {len(rows)} candles")
    lookup = CandleLookup(lookup_candles)
    fetch_s = time.time() - t0
    print(f"live fetch took {fetch_s:.0f}s "
          f"(deadline {FETCH_DEADLINE_S / 60:.0f} min)")

    # --- 3. Eligibility ----------------------------------------------------
    print("\n== Eligibility (full 20-day window) ==")
    print(f"{'wallet':<20} {'fills':>5} {'closes':>6} "
          f"{'m60bp':>7} {'m600bp':>7} {'cov':>4} "
          f"{'maxDD%':>6} {'medHold':>7} {'topCoin':>10} {'elig':>5}")
    screened: list[dict] = []
    for label, address in wallets:
        fills = [f for f in fills_by_wallet[label]
                 if W_START_MS <= fill_time_ms(f) < W_END_MS]
        res = screen_wallet(label, address, fills, lookup,
                            n_fetched=len(fills_by_wallet[label]))
        screened.append(res)
        m60 = res["markout_60s_bp"]
        m600 = res["markout_600s_bp"]
        dd = res["max_dd_pct"]
        mh = res["median_hold_h"]
        print(f"{label:<20} {res['n_fills']:>5} {res['n_closes']:>6} "
              f"{(f'{m60:.1f}' if m60 is not None else '-'):>7} "
              f"{(f'{m600:.1f}' if m600 is not None else '-'):>7} "
              f"{res['markout_coverage']:>4.0%} "
              f"{(f'{dd:.1f}' if dd is not None else '-'):>6} "
              f"{(f'{mh:.2f}h' if mh is not None else '-'):>7} "
              f"{res['top_coin'] + ' ' + f'{res['top_coin_share']:.0%}':>10} "
              f"{'YES' if res['eligible'] else 'no':>5}")
        if res["truncated_2000_cap"]:
            print(f"    NOTE: {label} hit the 2000-fill cap; earliest "
                  f"fill {_fmt_ms(res['earliest_ms'])} (window start "
                  f"{_fmt_ms(W_START_MS)}) — early-window coverage "
                  f"truncated")
        for r in res["reasons"]:
            print(f"    fail: {r}")

    eligible = [r for r in screened if r["eligible"]]
    print(f"\neligible: {len(eligible)}/{len(screened)}")

    # --- 4. Copy simulation ------------------------------------------------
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
              f"exit-missed={s['n_exit_missed']}")
        print(f"  median gap ${mg if mg is None else round(mg, 2)} | "
              f"median leader edge "
              f"${me if me is None else round(me, 2)} | "
              f"median gap share "
              f"{share if share is None else f'{share:.1%}'}")
        print(f"  total leader edge ${s['total_leader_edge_usd']:,.2f} | "
              f"total follower net ${s['total_follower_net_usd']:,.2f} | "
              f"fees ${s['total_fees_usd']:,.2f} | "
              f"book net ${s['book_net_usd']:,.2f}")

    print("\n== Gap ledger ==")
    _show("W1", w1)
    _show("W2", w2)
    _show("combined", combined)

    verdict = gate_verdict(combined)
    print(f"\nGATE: {verdict['verdict']}")
    for r in verdict["reasons"]:
        print(f"  - {r}")

    # --- 5. Save results ----------------------------------------------------
    results = {
        "window_ms": [W_START_MS, W_MID_MS, W_END_MS],
        "fetch_seconds": round(fetch_s, 1),
        "fetch_failures": fetch_failures,
        "candle_failures": candle_failures,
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
