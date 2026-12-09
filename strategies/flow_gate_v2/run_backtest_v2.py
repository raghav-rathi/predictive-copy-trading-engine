"""Backtest runner for flow_gate_v2 (batch 60).

Paper only. Gates the two registry winners —
``day_of_week_effect`` (batch 49) and ``hammer`` (batch 52) —
on the WEEKLY cross-sectional top-wallet flow z-score (see
``flow_weekly.py`` / ``gate_weekly.py``), and compares gated
vs ungated on the batch-60 window
t in [1773525600000, 1796824800000) (2026-03-14 22:00 UTC ->
2026-12-09 14:00 UTC exclusive) under TWO cost models:

* taker: 0.045% fee + 0.01% slippage per side = 11bp round trip
  (the house standard in every strategy's risk.py).
* maker-with-haircut: 0.015% maker fee + 0.03% adverse-selection
  haircut per side = 9bp round trip (ledger experiment #5 model).

Flow data: batch 59's cached ``daily_flows.json`` (read-only)
plus a fresh increment fetch [Dec 8 00:00, Dec 9 14:00) that
rebuilds Dec 8 as a full day and records Dec 9 (partial).
``--use-cache`` reuses ``weekly_flows.json`` from a previous
run instead of fetching. A failed wallet/range is retried
once; a range that still fails is recorded in the fetch log
and flagged in ``results.json`` — never silently treated as
complete.

Gate verdict (fixed a priori): PASS only if the COMBINED
(both strategies, all coins) gated book beats the ungated
book on BOTH net PnL and profit factor under the
maker-haircut model. If it fails, the verdict is FAIL with
the table as evidence — no threshold or window tuning.

Usage (from repo root):
    python3 strategies/flow_gate_v2/run_backtest_v2.py [--use-cache]
"""

import argparse
import dataclasses
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dow_ind
from strategies.day_of_week_effect import risk as dow_risk
from strategies.day_of_week_effect import signals as dow_sig
from strategies.flow_gate_v2 import flow_weekly as fw
from strategies.flow_gate_v2 import gate_weekly as gw
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig
from strategies.wallet_flow_gate import flow as daily_flow

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_PATH = Path(__file__).resolve().parent / "results.json"

START_MS = fw.START_MS
END_MS = fw.END_MS
COINS = fw.COINS

# Cost models (per-side rates; the harness charges fee+slippage on
# entry notional and again on exit notional).
TAKER_FEE_RATE = 0.00045       # Hyperliquid base taker fee
TAKER_SLIPPAGE_RATE = 0.0001   # house slippage assumption
MAKER_FEE_RATE = 0.00015       # Hyperliquid base maker fee
MAKER_SLIPPAGE_RATE = 0.00030  # adverse-selection haircut, per side
COST_MODELS = {
    "taker_11bp": (TAKER_FEE_RATE, TAKER_SLIPPAGE_RATE),
    "maker_haircut_9bp": (MAKER_FEE_RATE, MAKER_SLIPPAGE_RATE),
}

STRATEGIES = {
    "day_of_week_effect": {
        "indicators": dow_ind.add_indicators,
        "signals": dow_sig.add_signals,
        "risk": dow_risk.RISK,
        "warmup": dow_risk.WARMUP,
    },
    "hammer": {
        "indicators": ham_ind.add_indicators,
        "signals": ham_sig.add_signals,
        "risk": ham_risk.RISK,
        "warmup": ham_risk.WARMUP,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = REPO_ROOT / "data" / "candles" / f"{coin}_1h.csv"
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def _sharpe_maxdd(equity: pd.Series, bars_per_year: int = 8760):
    rets = equity.pct_change().fillna(0)
    sharpe = float(rets.mean() / rets.std() * math.sqrt(bars_per_year)) if rets.std() > 0 else 0.0
    dd = (equity - equity.cummax()) / equity.cummax()
    return sharpe, float(dd.min() * 100)


def _summarise(trades: pd.DataFrame) -> dict:
    """Trade-level summary: net/gross/fees/PF/win rate/expectancy."""
    if len(trades) == 0 or "net_pnl" not in trades.columns:
        return {"trades": 0, "win_rate": 0.0, "net_pnl_usd": 0.0,
                "gross_pnl_usd": 0.0, "total_fees_usd": 0.0,
                "profit_factor": 0.0, "expectancy_usd": 0.0}
    wins = trades[trades["net_pnl"] > 0]
    gross_win = float(wins["net_pnl"].sum())
    gross_loss = float(-trades[trades["net_pnl"] <= 0]["net_pnl"].sum())
    pf = gross_win / gross_loss if gross_loss > 0 else (
        float("inf") if gross_win > 0 else 0.0)
    return {
        "trades": int(len(trades)),
        "win_rate": float(len(wins) / len(trades)),
        "net_pnl_usd": float(trades["net_pnl"].sum()),
        "gross_pnl_usd": float(trades["gross_pnl"].sum()),
        "total_fees_usd": float(trades["fees_usd"].sum()),
        "profit_factor": float(pf),
        "expectancy_usd": float(trades["net_pnl"].mean()),
    }


def _run_cell(df: pd.DataFrame, risk, coin: str, warmup: int) -> dict:
    res = run_backtest(df, risk, coin=coin, interval="1h",
                       warmup=warmup, use_funding=False)
    m = res.metrics()
    out = _summarise(res.trades)
    out["sharpe"] = m["sharpe"]
    out["max_dd_pct"] = m["max_dd_pct"]
    out["end_equity"] = float(res.equity.iloc[-1])
    return out, res


def _dedupe_fills(fills: list) -> list:
    """Deduplicate fills by tid (fallback: coin/time/px/sz)."""
    seen: dict = {}
    for f in fills:
        if not isinstance(f, dict):
            continue
        tid = f.get("tid")
        key = ("tid", str(tid)) if tid is not None else (
            "raw", str(f.get("coin", "")), str(f.get("time", "")),
            str(f.get("px", "")), str(f.get("sz", "")))
        seen[key] = f
    return sorted(seen.values(),
                  key=lambda f: int(float(f.get("time", 0) or 0)))


def _retry_failed_wallets(fetched: dict, wallets) -> dict:
    """Retry pass for wallets whose increment fetch errored.

    First a second urllib attempt (transient failures do clear),
    then the curl fallback (``flow_weekly.fetch_fills_paged_curl``)
    — probed 2026-12-09, curl returns the identical payloads
    complete where urllib truncates them with IncompleteRead.
    Returns the updated fetched dict; each retried wallet gets a
    ``retried`` flag and its fills merged (deduped by tid).
    The egress proxy truncates large responses intermittently,
    so a single failed chunk is retried, not trusted as empty.
    """
    addr = {label: address for label, address in wallets}
    for label, result in list(fetched.items()):
        meta = result.get("meta", {}) or {}
        failed = result.get("error") is not None or bool(meta.get("errors"))
        if not failed:
            continue
        print(f"  retrying {label} (error={result.get('error') or meta.get('errors')}) ...")
        time.sleep(5)
        ok = False
        try:
            res = daily_flow.fetch_fills_paged(
                addr[label], fw.INCREMENT_START_MS, fw.INCREMENT_END_MS)
            if not (res["meta"].get("errors")):
                merged = _dedupe_fills(list(result.get("fills", [])) + res["fills"])
                fetched[label] = {"fills": merged, "error": None,
                                  "address": addr[label],
                                  "meta": res["meta"], "retried": True}
                print(f"  {label} urllib retry: {len(merged)} fills "
                      f"(was {len(result.get('fills', []))})")
                ok = True
        except Exception as exc:  # noqa: BLE001 - falls through to curl
            fetched[label]["error"] = (
                f"{fetched[label].get('error')} | urllib retry failed: "
                f"{type(exc).__name__}: {exc}")
        if ok:
            continue
        print(f"  {label}: urllib retry failed, trying curl fallback ...")
        try:
            res = fw.fetch_fills_paged_curl(
                addr[label], fw.INCREMENT_START_MS, fw.INCREMENT_END_MS)
            merged = _dedupe_fills(list(result.get("fills", [])) + res["fills"])
            curl_errors = (res["meta"] or {}).get("errors") or []
            fetched[label] = {
                "fills": merged,
                # A curl fetch that itself recorded chunk errors is
                # partial: keep the error flag so the run reports
                # the gap instead of silently trusting the fills.
                "error": ("curl partial: " + "; ".join(curl_errors)
                          if curl_errors else None),
                "address": addr[label],
                "meta": res["meta"], "retried": True,
                "transport": "curl"}
            print(f"  {label} curl retry: {len(merged)} fills"
                  + (f" (PARTIAL: {curl_errors})" if curl_errors else ""))
        except Exception as exc:  # noqa: BLE001 - recorded, run continues
            fetched[label]["error"] = (
                f"{fetched[label].get('error')} | curl retry failed: "
                f"{type(exc).__name__}: {exc}")
            fetched[label]["retried"] = True
    return fetched


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--use-cache", action="store_true",
                    help="reuse weekly_flows.json instead of fetching")
    args = ap.parse_args()

    # ---- flow data ------------------------------------------------------
    if args.use_cache:
        daily, weekly, z, counts, payload = fw.load_weekly_flows()
        fetch_log = payload.get("fetch_log", {})
        stats = payload.get("stats", {})
        print(f"loaded cached weekly flows: {len(daily)} days, "
              f"increment fills={stats.get('total_fills', '?')}")
    else:
        cached_flows, cached_counts, cached_payload = (
            fw.load_cached_daily_flows())
        print(f"cached daily flows: {len(cached_flows)} days "
              f"({cached_flows.index[0].strftime('%Y-%m-%d')} -> "
              f"{cached_flows.index[-1].strftime('%Y-%m-%d')}), "
              f"{cached_payload.get('stats', {}).get('total_fills', '?')} fills")
        wallets = daily_flow.load_vault_wallets()
        print(f"fetching increment fills for {len(wallets)} vault wallets "
              f"[2026-12-08T00:00:00Z -> 2026-12-09T14:00:00Z) ...")
        t0 = time.monotonic()
        fetched = fw.fetch_increment(wallets)
        fetched = _retry_failed_wallets(fetched, wallets)
        fetch_log = {}
        for label, result in fetched.items():
            meta = result.get("meta", {})
            fetch_log[label] = {
                "address": result.get("address"),
                "fills": len(result.get("fills", [])),
                "error": result.get("error"),
                "chunks": meta.get("chunks"),
                "subdivisions": meta.get("subdivisions"),
                "truncated_chunks": meta.get("truncated_chunks"),
                "errors": meta.get("errors"),
                "timed_out": meta.get("timed_out"),
                "retried": bool(result.get("retried")),
                "transport": result.get("transport", "urllib"),
            }
            print(f"  {label}: {len(result.get('fills', []))} fills, "
                  f"chunks={meta.get('chunks')} "
                  f"subdiv={meta.get('subdivisions')} "
                  f"err={result.get('error') or meta.get('errors') or '-'}")
        print(f"fetch done in {(time.monotonic() - t0):.0f}s")
        daily, counts, stats = fw.merge_increment(
            cached_flows, cached_counts, fetched)
        stats["cached_stats"] = cached_payload.get("stats", {})
        stats["cached_days"] = len(cached_flows)
        weekly = fw.weekly_flows(daily)
        z = fw.weekly_flow_z(weekly)
        fw.save_weekly_flows(daily, weekly, z, counts, stats, fetch_log)
        print(f"weekly flows: {len(daily)} days, "
              f"increment fills={stats['total_fills']}, "
              f"tracked={stats['tracked_fills']}, "
              f"unsigned={stats['unsigned_fills']}, "
              f"untracked-coin={stats['untracked_coin_fills']}")
        incomplete = [l for l, r in fetched.items()
                      if r.get("error") is not None
                      or (r.get("meta", {}) or {}).get("errors")]
        if incomplete:
            print(f"WARNING: incomplete increment fetch for: {incomplete} "
                  f"— affected days are flagged in results.json, "
                  f"not silently treated as complete.")
    if z is None or len(z) == 0:
        print("ERROR: no weekly z — cannot build the gate.")
        sys.exit(1)
    print(f"weekly flow z: first non-NaN day per coin: "
          + ", ".join(
              f"{c}={z[c].first_valid_index().strftime('%Y-%m-%d') if z[c].first_valid_index() is not None else 'none'}"
              for c in COINS))

    # ---- gated vs ungated ----------------------------------------------
    results: dict = {
        "window": {"start_ms": START_MS, "end_ms": END_MS,
                   "start": "2026-03-14T22:00:00Z",
                   "end": "2026-12-09T14:00:00Z",
                   "bars": {c: int(len(load_coin(c))) for c in COINS}},
        "gate": {"type": "weekly_flow_z", "window_days": fw.WINDOW_DAYS,
                 "trailing_weeks": fw.TRAILING_WEEKS,
                 "z_threshold": fw.Z_THRESHOLD,
                 "rule": "long only when weekly z > 0, short only when weekly z < 0; "
                         "NaN/zero vetoes; exits never gated"},
        "cost_models": {
            "taker_11bp": "0.045% fee + 0.01% slippage per side",
            "maker_haircut_9bp": "0.015% maker fee + 0.03% adverse-selection haircut per side",
        },
        "flow_stats": stats,
        "fetch_log": fetch_log,
        "strategies": {},
        "verdict": "see BACKTEST.md",
    }

    trade_frames: dict = {}
    for slug, spec in STRATEGIES.items():
        results["strategies"][slug] = {}
        for coin in COINS:
            base = spec["signals"](spec["indicators"](load_coin(coin)))
            gated_df, gstats = gw.apply_weekly_flow_gate(base, z, coin)
            results["strategies"][slug][coin] = {"gate": gstats}
            for model, (fee, slip) in COST_MODELS.items():
                risk = dataclasses.replace(spec["risk"], fee_rate=fee,
                                           slippage_rate=slip)
                ung, res_ung = _run_cell(base, risk, coin, spec["warmup"])
                gat, res_gat = _run_cell(gated_df, risk, coin, spec["warmup"])
                trade_frames[(slug, model, coin, "ungated")] = res_ung.trades
                trade_frames[(slug, model, coin, "gated")] = res_gat.trades
                results["strategies"][slug][coin][model] = {
                    "ungated": ung, "gated": gat,
                    "vetoed_trades": ung["trades"] - gat["trades"],
                    "net_delta_usd": gat["net_pnl_usd"] - ung["net_pnl_usd"],
                }
                print(f"{slug} {coin} {model}: ungated "
                      f"tr={ung['trades']} net=${ung['net_pnl_usd']:.2f} "
                      f"PF={ung['profit_factor']:.2f} "
                      f"win%={100 * ung['win_rate']:.1f} | gated "
                      f"tr={gat['trades']} net=${gat['net_pnl_usd']:.2f} "
                      f"PF={gat['profit_factor']:.2f} "
                      f"win%={100 * gat['win_rate']:.1f} | vetoed "
                      f"signals L{gstats['long_vetoed']}/S{gstats['short_vetoed']} "
                      f"delta=${gat['net_pnl_usd'] - ung['net_pnl_usd']:.2f}")

    # ---- combined per strategy per cost model ---------------------------
    results["combined"] = {}
    for slug, spec in STRATEGIES.items():
        results["combined"][slug] = {}
        for model in COST_MODELS:
            combo = {}
            for key in ("ungated", "gated"):
                frames = [trade_frames[(slug, model, c, key)]
                          for c in COINS]
                all_trades = pd.concat(frames, ignore_index=True) \
                    if frames else pd.DataFrame()
                combo[key] = _summarise(all_trades)
            vetoed = sum(
                results["strategies"][slug][c][model]["vetoed_trades"]
                for c in COINS)
            ung_f, gat_f = combo["ungated"], combo["gated"]
            results["combined"][slug][model] = {
                "ungated": ung_f, "gated": gat_f,
                "vetoed_trades": vetoed,
                "net_delta_usd": gat_f["net_pnl_usd"] - ung_f["net_pnl_usd"],
            }
            print(f"COMBINED {slug} {model}: ungated "
                  f"tr={ung_f['trades']} net=${ung_f['net_pnl_usd']:.2f} | "
                  f"gated tr={gat_f['trades']} "
                  f"net=${gat_f['net_pnl_usd']:.2f} | "
                  f"vetoed_trades={vetoed} "
                  f"delta=${gat_f['net_pnl_usd'] - ung_f['net_pnl_usd']:.2f}")

    # ---- combined across both strategies: the gate verdict --------------
    both = {}
    for model in COST_MODELS:
        combo = {}
        for key in ("ungated", "gated"):
            frames = [trade_frames[(slug, model, c, key)]
                      for slug in STRATEGIES for c in COINS]
            all_trades = pd.concat(frames, ignore_index=True) \
                if frames else pd.DataFrame()
            combo[key] = _summarise(all_trades)
        both[model] = combo
        print(f"COMBINED BOTH {model}: ungated tr={combo['ungated']['trades']} "
              f"net=${combo['ungated']['net_pnl_usd']:.2f} "
              f"PF={combo['ungated']['profit_factor']:.2f} | gated "
              f"tr={combo['gated']['trades']} "
              f"net=${combo['gated']['net_pnl_usd']:.2f} "
              f"PF={combo['gated']['profit_factor']:.2f}")
    results["combined_both"] = both
    hc = both["maker_haircut_9bp"]
    gate_pass = (hc["gated"]["profit_factor"] > hc["ungated"]["profit_factor"]
                 and hc["gated"]["net_pnl_usd"] > hc["ungated"]["net_pnl_usd"])
    results["gate_verdict"] = {
        "pass": bool(gate_pass),
        "verdict": ("PASS" if gate_pass else "FAIL"),
        "rule": "combined gated PF > ungated PF AND combined gated net > "
                "ungated net under maker_haircut_9bp",
        "maker_haircut_9bp": {
            "ungated_net_usd": hc["ungated"]["net_pnl_usd"],
            "gated_net_usd": hc["gated"]["net_pnl_usd"],
            "ungated_pf": hc["ungated"]["profit_factor"],
            "gated_pf": hc["gated"]["profit_factor"],
        },
    }
    print(f"GATE VERDICT: {results['gate_verdict']['verdict']} "
          f"(gated net ${hc['gated']['net_pnl_usd']:.2f} PF "
          f"{hc['gated']['profit_factor']:.2f} vs ungated net "
          f"${hc['ungated']['net_pnl_usd']:.2f} PF "
          f"{hc['ungated']['profit_factor']:.2f})")

    with open(RESULTS_PATH, "w") as fh:
        json.dump(results, fh, indent=1, default=str)
    print(f"wrote {RESULTS_PATH}")
    print("JSON:" + json.dumps(results["combined"]))


if __name__ == "__main__":
    main()
