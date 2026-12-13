"""Runner for dow_weekday_profile (batch 64).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797170400000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), and partitions each slug's SAME closed trades by
entry weekday (UTC, from entry_t). dow ex-Thursday / Thursday-only
books and Thursday share of dow net; hammer profile is the control.
Diagnostic partition — never double-counted.

Gate (CALIBRATION.md, pre-registered, haircut primary): PASS only
if ex-Thursday dow net-positive AND >=3 dow entry weekdays
net-positive.

Usage (from repo root):
    python3 strategies/dow_weekday_profile/run_dow_weekday_profile.py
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
from strategies.dow_weekday_profile import risk as cfg
from strategies.dow_weekday_profile import weekday_profile as wp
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
    out = base_out(bars, "Per-weekday / ex-Thursday / Thursday-only numbers "
                         "partition the same closed trades per slug (entry "
                         "weekday UTC); hammer is the control. "
                         "Never double-count.")
    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_book(frames, model)
        dow = trades[trades["underlying"] == "day_of_week_effect"]
        hammer = trades[trades["underlying"] == "hammer"]
        dow_wd = wp.per_weekday(dow)
        hammer_wd = wp.per_weekday(hammer)
        ex_thu = wp.ex_thursday(dow)
        thu = wp.thursday_only(dow)
        share = wp.thursday_share(dow)
        checks = {"day_of_week_effect": wp.partition_check(dow),
                  "hammer": wp.partition_check(hammer)}
        out["books"][model] = {
            "per_slug": per_slug, "combined": grand,
            "dow_per_weekday": dow_wd, "hammer_per_weekday": hammer_wd,
            "dow_ex_thursday": ex_thu, "dow_thursday_only": thu,
            "dow_thursday_share_of_net": share,
            "partition_checks": checks,
        }
        print_books(model, per_slug, grand)
        for name in wp.WEEKDAY_NAMES:
            print(_row(f"{model} DOW {name}", dow_wd[name]))
        print(_row(f"{model} DOW ex_Thu", ex_thu))
        print(_row(f"{model} DOW Thu_only", thu))
        print(f"{model} DOW Thursday share of net: "
              + ("n/a" if share is None else f"{100 * share:.1f}%"))
        for name in wp.WEEKDAY_NAMES:
            print(_row(f"{model} HAMMER {name}", hammer_wd[name]))
        for slug, check in checks.items():
            print(f"{model} {slug} partition exact: "
                  f"{check['partitions_exactly']} "
                  f"(trades {check['slice_trades_sum']}/{check['pooled_trades']}, "
                  f"net ${check['slice_net_sum_usd']:.2f}/"
                  f"${check['pooled_net_usd']:.2f})")
        if model == "haircut":
            gate = wp.evaluate_gate(dow_wd, ex_thu)
            out["gate"] = gate
            out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    gate = out["gate"]
    print(f"GATE (haircut): ex_thursday_positive={gate['ex_thursday_positive']} "
          f"weekdays_positive={gate['weekdays_positive_count']}/7 "
          f"{gate['weekdays_net_positive']} verdict={out['verdict']}")
    write_results(out)


if __name__ == "__main__":
    main()
