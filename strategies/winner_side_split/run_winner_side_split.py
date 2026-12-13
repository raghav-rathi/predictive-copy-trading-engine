"""Runner for winner_side_split (batch 64).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797170400000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), pools every closed trade, and partitions that SAME
trade set per side, per (slug, side), and leave-one-side-out.
Diagnostic partition — never double-counted; no side-only reruns.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if both pooled sides net-positive AND each slug has a net-positive
side with >=30 trades.

Usage (from repo root):
    python3 strategies/winner_side_split/run_winner_side_split.py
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
from strategies.winner_side_split import risk as cfg
from strategies.winner_side_split import side_split as ss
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
    """(per-slug combined, grand combined, pooled tagged trades)."""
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
                  columns=["underlying", "coin", "side", "entry_t",
                           "net_pnl", "gross_pnl", "fees_usd"]))
    return per_slug, combine_results(all_pairs), pooled


def base_out(bars, note):
    return {
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "bars": bars,
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "diagnostic_note": note,
        "books": {},
    }


def print_books(model, per_slug, grand):
    for slug in UNDERLYINGS:
        print(_row(f"{model} {slug} COMBINED", per_slug[slug])
              + f" sharpe={per_slug[slug]['sharpe']:.2f} "
                f"maxDD={per_slug[slug]['max_dd_pct']:.1f}%")
    print(_row(f"{model} BOTH COMBINED", grand)
          + f" sharpe={grand['sharpe']:.2f} maxDD={grand['max_dd_pct']:.1f}%")


def write_results(out):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")



def main() -> None:
    frames, bars = build_frames()
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in cfg.COINS))
    out = base_out(bars, "Per-side / per-(slug,side) / leave-one-side-out "
                         "numbers partition the same pooled closed trades; "
                         "leave-one-side-out equals the opposite side. "
                         "Never double-count.")
    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(frames, model)
        sides = ss.per_side(trades)
        cells = ss.per_slug_side(trades, cfg.UNDERLYINGS)
        loso = ss.leave_one_side_out(trades)
        check = ss.partition_check(trades)
        out["books"][model] = {
            "per_slug": per_slug, "combined": grand,
            "per_side": sides, "per_slug_side": cells,
            "leave_one_side_out": loso, "partition_check": check,
        }
        print_books(model, per_slug, grand)
        for side in ss.SIDES:
            print(_row(f"{model} SIDE {side}", sides[side]))
        for key in sorted(cells):
            print(_row(f"{model} CELL {key}", cells[key]))
        for key in sorted(loso):
            print(_row(f"{model} LOSO {key}", loso[key]))
        print(f"{model} partition exact: {check['partitions_exactly']} "
              f"(trades {check['slice_trades_sum']}/{check['pooled_trades']}, "
              f"net ${check['slice_net_sum_usd']:.2f}/${check['pooled_net_usd']:.2f})")
        if model == "haircut":
            gate = ss.evaluate_gate(sides, cells, cfg.UNDERLYINGS)
            out["gate"] = gate
            out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    gate = out["gate"]
    print(f"GATE (haircut): both_sides_positive={gate['both_sides_positive']} "
          f"each_slug_positive_side={gate['each_slug_has_positive_side']} "
          f"verdict={out['verdict']}")
    write_results(out)


if __name__ == "__main__":
    main()
