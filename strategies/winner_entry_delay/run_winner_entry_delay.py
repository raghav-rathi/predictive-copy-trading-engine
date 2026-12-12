"""Runner for winner_entry_delay (batch 63).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797084000000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs; taker 11bp as
sensitivity), with entry signals shifted 0/+1/+2/+4 bars later and
exit logic untouched. Full rerun per delay: occupancy and sizing
re-compound, holds shorten against the original exit schedule.

Gate (CALIBRATION.md, pre-registered): PASS only if the +2-bar
delay retains >= 50% of baseline net AND stays net-positive,
combined book, haircut costs.

Usage (from repo root):
    python3 strategies/winner_entry_delay/run_winner_entry_delay.py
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
from strategies.winner_entry_delay import delay as dl
from strategies.winner_entry_delay import risk as delay_risk
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": delay_risk.RISK_DOWE_HAIRCUT,
        "risk_taker": delay_risk.RISK_DOWE_TAKER, "warmup": delay_risk.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": delay_risk.RISK_HAMMER_HAIRCUT,
        "risk_taker": delay_risk.RISK_HAMMER_TAKER, "warmup": delay_risk.WARMUP_HAMMER,
    },
}
SIGNAL_COLS = dl.ENTRY_COLS + dl.EXIT_COLS


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= dl.START_MS) & (df["t"] < dl.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames, bars = {}, {}
    for slug, cfg in UNDERLYINGS.items():
        for coin in dl.COINS:
            raw = load_coin(coin)
            bars[coin] = len(raw)
            df = cfg["signals"](cfg["indicators"](raw))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in dl.COINS))

    def run_book(model: str, k: int):
        """Returns (per-slug combined, grand combined) at entry delay k."""
        per_slug, all_pairs = {}, []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in dl.COINS:
                df = dl.shift_entry_signals(frames[(slug, coin)], k)
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
            per_slug[slug] = combine_results(pairs)
            all_pairs.extend(pairs)
        return per_slug, combine_results(all_pairs)

    out = {
        "window": {"start_ms": dl.START_MS, "end_ms": dl.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "mechanics": ("entry signals shifted +k bars; exit signals, stops, "
                      "trails, max-hold, sizing untouched; full rerun per delay"),
        "bars": bars,
        "books": {},
    }

    for model in ("haircut", "taker"):
        out["books"][model] = {}
        baseline = None
        for k in dl.DELAYS:
            per_slug, grand = run_book(model, k)
            if k == 0:
                baseline = (per_slug, grand)
            entry = {**per_slug, "combined": grand}
            if k != 0:
                entry["retention_vs_baseline"] = {
                    slug: dl.retention(per_slug[slug], baseline[0][slug])
                    for slug in UNDERLYINGS
                }
                entry["retention_vs_baseline"]["combined"] = dl.retention(
                    grand, baseline[1])
            out["books"][model][f"delay_{k}"] = entry
            for slug in UNDERLYINGS:
                print(_row(f"DELAY+{k} {model} {slug} COMBINED", per_slug[slug]))
            print(_row(f"DELAY+{k} {model} BOTH COMBINED", grand))
            if k != 0:
                r = entry["retention_vs_baseline"]["combined"]
                print(f"DELAY+{k} {model} RETENTION combined: "
                      f"net={100 * r['net_retention']:.1f}% "
                      f"expectancy={100 * r['expectancy_retention']:.1f}% "
                      f"trades={100 * r['trade_retention']:.1f}% "
                      f"net_delta=${r['net_delta_usd']:.2f}")

    # ---- gate (haircut primary, +2 bars vs baseline) ----
    baseline = out["books"]["haircut"]["delay_0"]["combined"]
    delayed = out["books"]["haircut"][f"delay_{dl.GATE_DELAY}"]["combined"]
    gate = dl.evaluate_gate(delayed, baseline)
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: baseline_net=${baseline['net_pnl_usd']:.2f} "
          f"delay+{dl.GATE_DELAY}_net=${delayed['net_pnl_usd']:.2f} "
          f"net_retention={100 * gate['net_retention']:.1f}% "
          f"(>=50%: {gate['net_retention_ge_50pct']}) "
          f"net_positive={gate['delayed_net_positive']} "
          f"verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
