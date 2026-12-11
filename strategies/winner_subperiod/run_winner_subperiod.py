"""Runner for winner_subperiod (batch 62 temporal-stability diagnostic).

Paper only. Re-extracts the registry winners' closed trades exactly as
in winner_placebo's runner (data/candles/{BTC,ETH,HYPE}_1h.csv,
t in [1773525600000, 1796997600000), cascade_filter_v2 risk configs:
maker-haircut 9bp RT primary, taker 11bp headline sensitivity), then
splits by exit time into halves, thirds, and UTC calendar months, and
computes trailing-60-day rolling net -- per underlying and combined,
haircut model for all subperiod tables.

Diagnostic on the same trade set as winner_placebo/
selection_correction: NOT double-counted as new alpha.

Gate (CALIBRATION.md, pre-registered): PASS only if BOTH halves are
net-positive for EACH underlying.

Usage (from repo root):
    python3 strategies/winner_subperiod/run_winner_subperiod.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.cascade_filter_v2 import risk as filt_risk
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import risk as hammer_risk
from strategies.hammer import signals as hammer_sig
from strategies.winner_placebo import placebo as pl
from strategies.winner_subperiod import risk as cfg
from strategies.winner_subperiod import subperiod as sp

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": filt_risk.RISK_DOWE_HAIRCUT,
        "risk_taker": filt_risk.RISK_DOWE_TAKER, "warmup": dowe_risk.WARMUP,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": filt_risk.RISK_HAMMER_HAIRCUT,
        "risk_taker": filt_risk.RISK_HAMMER_TAKER, "warmup": hammer_risk.WARMUP,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= cfg.START_MS) & (df["t"] < cfg.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def extract(model: str):
    """Returns ({slug: metrics}, combined metrics, {slug: trades df})."""
    per_slug, all_pairs, trades = {}, [], {}
    for slug, u in UNDERLYINGS.items():
        pairs, frames = [], []
        for coin in cfg.COINS:
            df = load_coin(coin)
            df = u["signals"](u["indicators"](df))
            for col in cfg.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            risk = u["risk_haircut"] if model == "haircut" else u["risk_taker"]
            res = run_backtest(df, risk, coin=coin, interval="1h",
                               warmup=u["warmup"], use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
            if len(res.trades):
                tr = res.trades.copy()
                tr["coin"] = coin
                tr["underlying"] = slug
                frames.append(tr)
        per_slug[slug] = pl.combine_results(pairs)
        all_pairs.extend(pairs)
        trades[slug] = (pd.concat(frames, ignore_index=True)
                        .sort_values("exit_t").reset_index(drop=True))
    return per_slug, pl.combine_results(all_pairs), trades


def _fmt_slices(label: str, rows: list, key: str) -> None:
    for r in rows:
        print(f"{label} {key}={r[key]}: trades={r['trades']} "
              f"net=${r['net_pnl_usd']:.2f} PF={r['profit_factor']:.2f} "
              f"win%={100 * r['win_rate']:.1f} expectancy=${r['expectancy_usd']:.2f}")


def main() -> None:
    headline, haircut_trades = {}, {}
    for model in ("haircut", "taker"):
        per_slug, grand, trades = extract(model)
        headline[model] = {**per_slug, "combined": grand}
        if model == "haircut":
            haircut_trades = trades
        for slug in UNDERLYINGS:
            print(_row(f"REAL {model} {slug} COMBINED", per_slug[slug]))
        print(_row(f"REAL {model} BOTH COMBINED", grand))

    books = dict(haircut_trades)
    books["combined"] = (pd.concat(haircut_trades.values(), ignore_index=True)
                         .sort_values("exit_t").reset_index(drop=True))

    halves_edges = sp.slice_edges(cfg.START_MS, cfg.END_MS, 2)
    thirds_edges = sp.slice_edges(cfg.START_MS, cfg.END_MS, 3)
    out_books = {}
    for label, trades in books.items():
        halves = sp.split_by_edges(trades, halves_edges)
        thirds = sp.split_by_edges(trades, thirds_edges)
        months = sp.monthly(trades, cfg.START_MS, cfg.END_MS)
        rolling = sp.rolling_net(trades, cfg.START_MS, cfg.END_MS,
                                 cfg.ROLLING_WINDOW_DAYS)
        total_net = float(trades["net_pnl"].sum())
        for r in halves + thirds + months:
            r["share_of_total_net"] = (r["net_pnl_usd"] / total_net
                                       if total_net else 0.0)
        out_books[label] = {"halves": halves, "thirds": thirds,
                            "monthly": months, "rolling_60d": rolling}
        _fmt_slices(f"HALVES {label}", halves, "slice")
        _fmt_slices(f"THIRDS {label}", thirds, "slice")
        _fmt_slices(f"MONTHLY {label}", months, "month")
        s = rolling["summary"]
        print(f"ROLLING60 {label}: points={s['points']} "
              f"min=${s['min_net_usd']:.2f}@{s['min_end_iso'][:10]} "
              f"max=${s['max_net_usd']:.2f}@{s['max_end_iso'][:10]} "
              f"median=${s['median_net_usd']:.2f} "
              f"frac_pos={s['frac_positive']:.3f} last=${s['last_net_usd']:.2f}")

    gate = sp.evaluate_gate({slug: out_books[slug]["halves"]
                             for slug in UNDERLYINGS})
    verdict = "PASS" if gate["passes"] else "FAIL"
    print("GATE: " + " ".join(
        f"{slug} halves={[round(v, 2) for v in g['half_nets_usd']]} "
        f"both_pos={g['both_positive']}"
        for slug, g in gate["per_underlying"].items()) + f" verdict={verdict}")

    out = {
        "unit": "winner_subperiod",
        "batch": 62,
        "diagnostic_not_double_counted": True,
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "cost_models": cfg.COST_MODELS,
        "assignment": "by exit_t (PnL realisation); halves/thirds are "
                      "equal time slices of the window; months UTC calendar",
        "headline": headline,
        "subperiods_haircut": out_books,
        "gate": gate,
        "verdict": verdict,
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
