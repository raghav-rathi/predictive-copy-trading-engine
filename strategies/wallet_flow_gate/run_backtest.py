"""Backtest runner for wallet_flow_gate (batch 59).

Paper only. Gates the two registry winners — ``day_of_week_effect``
(batch 49) and ``hammer`` (batch 52) — on the daily cross-sectional
top-wallet flow z-score (see ``flow.py`` / ``gate.py``), and compares
gated vs ungated on the batch-59 window
t in [1773525600000, 1796738400000) (2026-03-14 22:00 UTC ->
2026-12-08 14:00 UTC exclusive) under TWO cost models:

* taker: 0.045% fee + 0.01% slippage per side = 11bp round trip
  (the house standard in every strategy's risk.py).
* maker-with-haircut: 0.015% maker fee + 0.03% adverse-selection
  haircut per side = 9bp round trip (ledger experiment #5 model).

Flow data: live ``userFillsByTime`` fetch for the 15 vault wallets
(``--use-cache`` reuses ``daily_flows.json`` from a previous fetch
instead). Fetch timebox 25 min; the fetch log is recorded in
``daily_flows.json`` and summarised in ``results.json``.

Usage (from repo root):
    python3 strategies/wallet_flow_gate/run_backtest.py [--use-cache]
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
from strategies.hammer import indicators as ham_ind
from strategies.hammer import risk as ham_risk
from strategies.hammer import signals as ham_sig
from strategies.wallet_flow_gate import flow, gate

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_PATH = Path(__file__).resolve().parent / "results.json"

START_MS = flow.START_MS
END_MS = flow.END_MS
COINS = flow.COINS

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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--use-cache", action="store_true",
                    help="reuse daily_flows.json instead of live fetching")
    args = ap.parse_args()

    # ---- flow data ------------------------------------------------------
    if args.use_cache:
        flows, counts, payload = flow.load_daily_flows()
        fetch_log = payload.get("fetch_log", {})
        agg_stats = payload.get("stats", {})
        print(f"loaded cached daily flows: {len(flows)} days, "
              f"{agg_stats.get('total_fills', '?')} fills")
    else:
        wallets = flow.load_vault_wallets()
        print(f"fetching fills for {len(wallets)} vault wallets "
              f"[{flow.ms_to_iso(START_MS)} -> {flow.ms_to_iso(END_MS)}), "
              f"timebox {flow.FETCH_TIMEBOX_S / 60:.0f} min ...")
        t0 = time.monotonic()
        fetched = flow.fetch_all_wallets(wallets, START_MS, END_MS)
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
            }
            print(f"  {label}: {len(result.get('fills', []))} fills, "
                  f"chunks={meta.get('chunks')} "
                  f"subdiv={meta.get('subdivisions')} "
                  f"err={result.get('error') or meta.get('errors') or '-'}")
        print(f"fetch done in {(time.monotonic() - t0) / 60:.1f} min")
        flows, counts, agg_stats = flow.daily_flows(fetched)
        flow.save_daily_flows(flows, counts, agg_stats, fetch_log)
        print(f"daily flows: {len(flows)} days, "
              f"total fills={agg_stats['total_fills']}, "
              f"tracked={agg_stats['tracked_fills']}, "
              f"unsigned={agg_stats['unsigned_fills']}, "
              f"untracked-coin={agg_stats['untracked_coin_fills']}")
    if flows is None or len(flows) == 0 or agg_stats.get("tracked_fills", 0) == 0:
        print("ERROR: no tracked-coin fills — cannot build the gate.")
        sys.exit(1)
    z = flow.flow_z(flows)
    print(f"flow z: first non-NaN day per coin: "
          + ", ".join(
              f"{c}={z[c].first_valid_index().strftime('%Y-%m-%d') if z[c].first_valid_index() is not None else 'none'}"
              for c in COINS))

    # ---- gated vs ungated ----------------------------------------------
    results: dict = {
        "window": {"start_ms": START_MS, "end_ms": END_MS,
                   "start": flow.ms_to_iso(START_MS),
                   "end": flow.ms_to_iso(END_MS),
                   "bars": {c: int(len(load_coin(c))) for c in COINS}},
        "cost_models": {
            "taker_11bp": "0.045% fee + 0.01% slippage per side",
            "maker_haircut_9bp": "0.015% maker fee + 0.03% adverse-selection haircut per side",
        },
        "flow_stats": agg_stats,
        "fetch_log": fetch_log,
        "strategies": {},
        "verdict": "see BACKTEST.md",
    }

    # Trade frames kept for exact combined PF / win-rate computation.
    trade_frames: dict = {}
    for slug, spec in STRATEGIES.items():
        results["strategies"][slug] = {}
        for coin in COINS:
            base = spec["signals"](spec["indicators"](load_coin(coin)))
            gated_df, gstats = gate.apply_flow_gate(base, z, coin)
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
    # Exact: concatenate the per-coin trade frames, then summarise.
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

    with open(RESULTS_PATH, "w") as fh:
        json.dump(results, fh, indent=1, default=str)
    print(f"wrote {RESULTS_PATH}")
    print("JSON:" + json.dumps(results["combined"]))


if __name__ == "__main__":
    main()
