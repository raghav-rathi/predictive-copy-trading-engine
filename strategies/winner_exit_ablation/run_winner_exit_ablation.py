"""Runner for winner_exit_ablation (batch 63).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv, filters to
t in [1773525600000, 1797084000000), reruns both registry winners
per coin under maker-haircut 9bp RT costs for each exit variant
(baseline, no hard stop, no chandelier, no ATR target,
signal-exit only, plus signal+maxhold diagnostic). Full rerun per
variant: occupancy/sizing re-compound. Sizing held identical when
the stop is removed (risk_frac scaled with stop multiple; see
ablation.py). Gate pre-registered in CALIBRATION.md.

Usage (from repo root):
    python3 strategies/winner_exit_ablation/run_winner_exit_ablation.py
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
from strategies.winner_exit_ablation import ablation as ab
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": (dowe_ind.add_indicators, dowe_sig.add_signals),
    "hammer": (hammer_ind.add_indicators, hammer_sig.add_signals),
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= ab.START_MS) & (df["t"] < ab.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames, bars = {}, {}
    for coin in ab.COINS:
        raw = load_coin(coin)
        bars[coin] = len(raw)
        for slug, (add_ind, add_sig) in UNDERLYINGS.items():
            frames[(slug, coin)] = add_sig(add_ind(raw.copy()))
    print(f"bars: {bars} window=[{ab.START_MS}, {ab.END_MS})")

    out = {
        "window": {"start_ms": ab.START_MS, "end_ms": ab.END_MS, "bars": bars},
        "cost_model": "maker-haircut 9bp RT (0.015% fee + 0.03% haircut/side)",
        "sizing_note": ("no-stop variants: stop_atr_mult=1000 with risk_frac "
                        "scaled x500, notional formula identical at equal equity"),
        "variants": {},
    }
    combined_nets = {}
    for variant in ab.VARIANTS:
        per_slug, all_pairs, trade_frames = {}, [], []
        slug_trades = {}
        for slug in UNDERLYINGS:
            pairs, sframes = [], []
            for coin in ab.COINS:
                df = frames[(slug, coin)]
                res = run_backtest(df, ab.risk_for(slug, variant), coin=coin,
                                   interval="1h", warmup=ab.WARMUPS[slug],
                                   use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    sframes.append(res.trades)
                    trade_frames.append(res.trades)
            per_slug[slug] = combine_results(pairs)
            slug_trades[slug] = (pd.concat(sframes, ignore_index=True)
                                 if sframes else pd.DataFrame())
            all_pairs.extend(pairs)
        combined = combine_results(all_pairs)
        pooled = (pd.concat(trade_frames, ignore_index=True)
                  if trade_frames else pd.DataFrame())
        combined_nets[variant] = combined["net_pnl_usd"]
        out["variants"][variant] = {
            **per_slug,
            "combined": combined,
            "diagnostics": {
                "combined": ab.trade_diagnostics(pooled),
                **{slug: ab.trade_diagnostics(slug_trades[slug])
                   for slug in UNDERLYINGS},
            },
        }
        for slug in UNDERLYINGS:
            print(_row(f"{variant} {slug}", per_slug[slug]))
        print(_row(f"{variant} COMBINED", combined))
        diag = out["variants"][variant]["diagnostics"]["combined"]
        print(f"  exits={diag['exit_reasons']} "
              f"mean_hold={diag['mean_hold_hours']:.1f}h "
              f"worst=${diag['worst_trade_usd']:.2f} "
              f"best=${diag['best_trade_usd']:.2f}")

    # Identity check: (c) must reproduce baseline exactly.
    base = out["variants"]["baseline"]["combined"]
    notarget = out["variants"]["no_atr_target"]["combined"]
    out["no_atr_target_is_identity"] = bool(
        base["trades"] == notarget["trades"]
        and abs(base["net_pnl_usd"] - notarget["net_pnl_usd"]) < 1e-9)
    print(f"IDENTITY no_atr_target == baseline: "
          f"{out['no_atr_target_is_identity']}")

    gate = ab.evaluate_gate(combined_nets)
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: {gate} verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
