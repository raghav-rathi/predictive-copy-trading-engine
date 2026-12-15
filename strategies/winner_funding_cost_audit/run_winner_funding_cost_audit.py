"""Runner for winner_funding_cost_audit (batch 66).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797343200000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), pools every closed trade, and applies the winner_funding_cost_audit
diagnostic to that SAME trade set. Diagnostic partition — never
double-counted. Gate pre-registered in CALIBRATION.md (haircut).

Usage (from repo root):
    python3 strategies/winner_funding_cost_audit/run_winner_funding_cost_audit.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
from strategies.winner_funding_cost_audit import risk as cfg
from strategies.winner_funding_cost_audit import funding_audit as core
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": cfg.RISK_DOWE_HAIRCUT,
        "risk_taker": cfg.RISK_DOWE_TAKER, "warmup": cfg.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": cfg.RISK_HAMMER_HAIRCUT,
        "risk_taker": cfg.RISK_HAMMER_TAKER, "warmup": cfg.WARMUP_HAMMER,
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
            f"expectancy=${m['expectancy_usd']:.2f}")


def build_frames():
    frames, bars = {}, {}
    for coin in cfg.COINS:
        raw = load_coin(coin)
        bars[coin] = int(len(raw))
        for slug, u in UNDERLYINGS.items():
            df = u["signals"](u["indicators"](raw.copy()))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    return frames, bars


def run_book(frames, model: str):
    per_slug, all_pairs, trade_frames = {}, [], []
    for slug, u in UNDERLYINGS.items():
        pairs = []
        for coin in cfg.COINS:
            df = frames[(slug, coin)]
            risk = u["risk_haircut"] if model == "haircut" else u["risk_taker"]
            res = run_backtest(df, risk, coin=coin, interval="1h",
                               warmup=u["warmup"], use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
            if len(res.trades):
                tr = res.trades.copy()
                tr["underlying"] = slug
                tr["coin"] = coin
                trade_frames.append(tr)
        per_slug[slug] = combine_results(pairs)
        all_pairs.extend(pairs)
    pooled = (pd.concat(trade_frames, ignore_index=True)
              if trade_frames else pd.DataFrame(
                  columns=["underlying", "coin", "side", "entry_t", "exit_t",
                           "exit_reason", "net_pnl", "gross_pnl", "fees_usd"]))
    return per_slug, combine_results(all_pairs), pooled


def load_funding() -> dict:
    """Hourly funding cache bound to the backtest window."""
    out = {}
    for coin in cfg.COINS:
        path = os.path.join(REPO_ROOT, "data", "funding", f"{coin}_1h.csv")
        df = pd.read_csv(path)
        df = df.drop_duplicates("t", keep="first").sort_values("t")
        out[coin] = df[(df["t"] >= cfg.START_MS)
                       & (df["t"] < cfg.END_MS)].reset_index(drop=True)
    return out


def main() -> None:
    frames, bars = build_frames()
    funding = load_funding()
    print("funding bars: " + " ".join(f"{c}={len(funding[c])}" for c in cfg.COINS))
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))
    out = {
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "bars": bars,
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "diagnostic_note": "Diagnostic on the same pooled closed trades; "
                           "slices partition/overlap that book and must "
                           "never be added as independent capital.",
        "books": {},
    }
    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(frames, model)
        analysis = core.analyze(trades, funding)
        out["books"][model] = {"per_slug": per_slug, "combined": grand,
                               "analysis": analysis}
        for slug in UNDERLYINGS:
            print(_row(f"{model} {slug} COMBINED", per_slug[slug])
                  + f" sharpe={per_slug[slug]['sharpe']:.2f} "
                    f"maxDD={per_slug[slug]['max_dd_pct']:.1f}%")
        print(_row(f"{model} BOTH COMBINED", grand)
              + f" sharpe={grand['sharpe']:.2f} maxDD={grand['max_dd_pct']:.1f}%")
        for line in core.summary_lines(analysis):
            print(f"{model} {line}")
        if model == "haircut":
            out["gate"] = analysis["gate"]
            out["verdict"] = "PASS" if analysis["gate"]["passes"] else "FAIL"
    print(f"GATE (haircut): verdict={out['verdict']} gate={out['gate']}")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
