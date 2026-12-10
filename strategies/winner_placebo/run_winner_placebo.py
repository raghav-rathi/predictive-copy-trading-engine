"""Runner for winner_placebo (batch 61 falsification).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796911200000), runs the two registry
winners (day_of_week_effect, hammer) unfiltered under the
maker-haircut 9bp RT cost model (cascade_filter_v2/risk.py configs),
taker 11bp as sensitivity, then:

(a) sign-flip permutation (10,000 flips) of closed-trade net PnLs,
    per underlying and pooled combined;
(b) entry-time-shift placebos: fixed +24/+48/+72/+168 (the last is
    a weekday-preserving control, excluded from the gate) and 200
    seeded random shifts, same k for both underlyings/all coins.

Gate (CALIBRATION.md, pre-registered): PASS only if combined
sign-flip p < 0.05 AND real combined net > 95th pct of random-shift
placebo combined nets.

Usage (from repo root):
    python3 strategies/winner_placebo/run_winner_placebo.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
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
    return df[(df["t"] >= pl.START_MS) & (df["t"] < pl.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames = {}  # (slug, coin) -> signal frame
    for slug, cfg in UNDERLYINGS.items():
        for coin in pl.COINS:
            df = load_coin(coin)
            df = cfg["signals"](cfg["indicators"](df))
            for col in pl.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={len(frames[('hammer', c)])}" for c in pl.COINS))

    out = {
        "window": {"start_ms": pl.START_MS, "end_ms": pl.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "real": {}, "sign_flip": {}, "fixed_shifts": {}, "random_shifts": {},
    }

    def run_all(model: str, shift_k: int = 0):
        """Returns {slug: combined dict}, grand combined, {slug: net pnls}."""
        per_slug, all_pairs, pnls = {}, [], {}
        for slug, cfg in UNDERLYINGS.items():
            pairs, slug_pnls = [], []
            for coin in pl.COINS:
                df = frames[(slug, coin)]
                if shift_k:
                    df = pl.shift_signals(df, shift_k)
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    slug_pnls.extend(res.trades["net_pnl"].tolist())
            per_slug[slug] = pl.combine_results(pairs)
            all_pairs.extend(pairs)
            pnls[slug] = slug_pnls
        return per_slug, pl.combine_results(all_pairs), pnls

    # ---- real (unshifted) runs, both cost models ----
    real_pnls = {}
    for model in ("haircut", "taker"):
        per_slug, grand, pnls = run_all(model)
        out["real"][model] = {**per_slug, "combined": grand}
        if model == "haircut":
            real_pnls = pnls
        for slug in UNDERLYINGS:
            print(_row(f"REAL {model} {slug} COMBINED", per_slug[slug]))
        print(_row(f"REAL {model} BOTH COMBINED", grand))

    # ---- (a) sign-flip permutation (haircut net PnLs) ----
    pooled = real_pnls["day_of_week_effect"] + real_pnls["hammer"]
    for label, pnls in list(real_pnls.items()) + [("combined", pooled)]:
        s = pl.sign_flip_test(pnls)
        out["sign_flip"][label] = s
        print(f"SIGNFLIP {label}: n={s['n_trades']} mean=${s['observed_mean_usd']:.2f} "
              f"total=${s['observed_total_usd']:.2f} PF={s['observed_pf']:.2f} "
              f"p_mean={s['p_mean']:.4f} p_pf={s['p_pf']:.4f} "
              f"flip_mean_p95=${s['flip_mean_p95']:.2f}")

    # ---- (b) fixed shifts (haircut) ----
    for k in pl.FIXED_SHIFTS:
        per_slug, grand, _ = run_all("haircut", shift_k=k)
        out["fixed_shifts"][str(k)] = {
            **{s: {"net_pnl_usd": per_slug[s]["net_pnl_usd"],
                   "trades": per_slug[s]["trades"]} for s in UNDERLYINGS},
            "combined_net_usd": grand["net_pnl_usd"],
            "combined_trades": grand["trades"],
            "weekday_preserving_control": bool(k % 168 == 0),
        }
        print(f"FIXEDSHIFT +{k}: combined net=${grand['net_pnl_usd']:.2f} "
              f"trades={grand['trades']} "
              + " ".join(f"{s}=${per_slug[s]['net_pnl_usd']:.2f}" for s in UNDERLYINGS))

    # ---- (b) random shifts (haircut) ----
    draws = pl.random_shift_draws()
    shift_nets = {slug: [] for slug in UNDERLYINGS}
    combined_nets = []
    for k in draws:
        per_slug, grand, _ = run_all("haircut", shift_k=k)
        for slug in UNDERLYINGS:
            shift_nets[slug].append(per_slug[slug]["net_pnl_usd"])
        combined_nets.append(grand["net_pnl_usd"])
    real_net = out["real"]["haircut"]["combined"]["net_pnl_usd"]
    out["random_shifts"] = {
        "seed": pl.SHIFT_SEED, "n_draws": len(draws), "draws_k": draws,
        "combined_net_usd": [round(v, 2) for v in combined_nets],
        "per_underlying_net_usd": {s: [round(v, 2) for v in shift_nets[s]]
                                   for s in UNDERLYINGS},
    }
    summaries = {}
    for slug in UNDERLYINGS:
        summaries[slug] = pl.distribution_summary(
            shift_nets[slug], out["real"]["haircut"][slug]["net_pnl_usd"])
    summaries["combined"] = pl.distribution_summary(combined_nets, real_net)
    out["random_shifts"]["summary"] = summaries
    for label, s in summaries.items():
        print(f"SHIFTPLACEBO {label}: real=${s['observed']:.2f} "
              f"placebo mean=${s['mean']:.2f} sd=${s['sd']:.2f} "
              f"p50=${s['p50']:.2f} p95=${s['p95']:.2f} max=${s['max']:.2f} "
              f"pct_rank={s['percentile_rank']:.1f} emp_p={s['empirical_p_ge']:.4f} "
              f"frac_pos={s['frac_placebo_positive']:.2f}")

    # ---- gate ----
    gate = pl.evaluate_gate(out["sign_flip"]["combined"]["p_mean"],
                            real_net, summaries["combined"]["p95"])
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: sign_flip_p={out['sign_flip']['combined']['p_mean']:.4f} "
          f"(<0.05: {gate['sign_flip_p_lt_0p05']}) real_net=${real_net:.2f} "
          f"placebo_p95=${summaries['combined']['p95']:.2f} "
          f"(real>p95: {gate['real_net_gt_placebo_p95']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
