"""Runner for winner_atr_stop_sweep (batch 66).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797343200000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), sweeping ONLY stop_atr_mult by scale
{0.75, 1.0, 1.25, 1.5, 2.0} of the 2.0xATR baseline. In-sample
sweep — selection caveat in CALIBRATION.md. Gate pre-registered
there (haircut, pooled).

Usage (from repo root):
    python3 strategies/winner_atr_stop_sweep/run_winner_atr_stop_sweep.py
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
from strategies.winner_atr_stop_sweep import risk as cfg
from strategies.winner_atr_stop_sweep import atr_stop as core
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


def run_cell(frames, model: str, scale: float):
    per_slug, all_pairs = {}, []
    for slug, u in UNDERLYINGS.items():
        base = u["risk_haircut"] if model == "haircut" else u["risk_taker"]
        risk = cfg.scaled_risk(base, scale)
        pairs = []
        for coin in cfg.COINS:
            df = frames[(slug, coin)]
            res = run_backtest(df, risk, coin=coin, interval="1h",
                               warmup=u["warmup"], use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
        per_slug[slug] = combine_results(pairs)
        all_pairs.extend(pairs)
    return {"per_slug": per_slug, "combined": combine_results(all_pairs)}


def main() -> None:
    frames, bars = build_frames()
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))
    out = {
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "bars": bars,
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "sweep_note": "In-sample stop_atr_mult sweep (scale of 2.0xATR "
                      "baseline); best cell is winner's-curse biased. "
                      "Counted print remains the 1.0x baseline book.",
        "books": {},
    }
    for model in ("haircut", "taker"):
        cells = {scale: run_cell(frames, model, scale)
                 for scale in cfg.STOP_SCALE_FACTORS}
        out["books"][model] = {str(s): c for s, c in cells.items()}
        if model == "haircut":
            for line in core.summary_lines(cells):
                print(f"{model} {line}")
            analysis = core.analyze(cells)
            out["analysis"] = analysis
            out["gate"] = analysis["gate"]
            out["verdict"] = "PASS" if analysis["gate"]["passes"] else "FAIL"
        else:
            for scale in sorted(cells):
                m = cells[scale]["combined"]
                print(f"taker scale={scale}x POOLED: trades={m['trades']} "
                      f"net=${m['net_pnl_usd']:.2f} "
                      f"PF={m['profit_factor']:.2f} "
                      f"exp=${m['expectancy_usd']:.2f} "
                      f"maxDD={m['max_dd_pct']:.1f}%")
    print(f"GATE (haircut): verdict={out['verdict']} gate={out['gate']}")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
