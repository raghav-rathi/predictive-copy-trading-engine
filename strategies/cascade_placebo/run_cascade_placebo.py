"""Runner for cascade_placebo (batch 61 falsification).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796911200000), builds both registry
winners with cascade_filter_v2 indicators, runs the real variants
(none / blanket6 / dir3) under maker-haircut 9bp RT (taker 11bp
sensitivity), then 200 seeded count-matched random-veto placebo
draws for dir3's veto count and 200 for blanket6's (matched per
underlying/coin/side; full backtest rerun per draw).

Gate (CALIBRATION.md, pre-registered): PASS only if dir3's combined
net improvement over none exceeds the 95th percentile of the
random-veto improvement distribution.

Usage (from repo root):
    python3 strategies/cascade_placebo/run_cascade_placebo.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.cascade_filter_v2 import indicators as filt_ind
from strategies.cascade_filter_v2 import risk as filt_risk
from strategies.cascade_filter_v2 import signals as filt_sig
from strategies.cascade_placebo import placebo as pl
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import risk as dowe_risk
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import risk as hammer_risk
from strategies.hammer import signals as hammer_sig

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
    frames = {}  # (slug, coin) -> raw signals + cascade indicators
    for slug, cfg in UNDERLYINGS.items():
        for coin in pl.COINS:
            df = load_coin(coin)
            df = cfg["signals"](cfg["indicators"](df))
            df = filt_ind.add_indicators(df)
            for col in ("long_entry", "short_entry", "long_exit", "short_exit"):
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={len(frames[('hammer', c)])}" for c in pl.COINS))

    out = {
        "window": {"start_ms": pl.START_MS, "end_ms": pl.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "real": {}, "veto_counts": {}, "placebos": {},
    }

    def run_frames(frame_map, model="haircut"):
        """frame_map: (slug, coin) -> df. Returns per-slug + grand combined."""
        per_slug, all_pairs = {}, []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in pl.COINS:
                df = frame_map[(slug, coin)]
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
            per_slug[slug] = pl.combine_results(pairs)
            all_pairs.extend(pairs)
        return per_slug, pl.combine_results(all_pairs)

    # ---- real variants, both cost models ----
    for model in ("haircut", "taker"):
        out["real"][model] = {}
        for variant in pl.VARIANTS:
            fmap = {k: filt_sig.apply_overlay(df, variant=variant)
                    for k, df in frames.items()}
            per_slug, grand = run_frames(fmap, model)
            out["real"][model][variant] = {**per_slug, "combined": grand}
            for slug in UNDERLYINGS:
                print(_row(f"REAL {model} {slug} {variant} COMBINED", per_slug[slug]))
            print(_row(f"REAL {model} BOTH {variant} COMBINED", grand))

    # ---- veto counts (the dose each placebo must match) ----
    counts = {}
    for variant in ("dir3", "blanket6"):
        counts[variant] = {}
        total = {"long": 0, "short": 0}
        for slug in UNDERLYINGS:
            counts[variant][slug] = {}
            for coin in pl.COINS:
                c = pl.veto_counts(frames[(slug, coin)], variant)
                counts[variant][slug][coin] = c
                total["long"] += c["long"]
                total["short"] += c["short"]
                print(f"VETOCOUNT {variant} {slug} {coin}: long={c['long']} short={c['short']}")
        counts[variant]["total"] = total
        print(f"VETOCOUNT {variant} TOTAL: long={total['long']} short={total['short']} "
              f"all={total['long'] + total['short']}")
    out["veto_counts"] = counts

    none_net = out["real"]["haircut"]["none"]["combined"]["net_pnl_usd"]
    none_net_slug = {s: out["real"]["haircut"]["none"][s]["net_pnl_usd"]
                     for s in UNDERLYINGS}

    # ---- random-veto placebos (haircut) ----
    for variant, seed in (("dir3", pl.DIR3_SEED), ("blanket6", pl.BLANKET6_SEED)):
        rng = np.random.default_rng(seed)
        improvements, slug_improvements = [], {s: [] for s in UNDERLYINGS}
        for _ in range(pl.N_DRAWS):
            fmap = {}
            for slug in UNDERLYINGS:
                for coin in pl.COINS:
                    fmap[(slug, coin)] = pl.apply_random_veto(
                        frames[(slug, coin)], counts[variant][slug][coin], rng)
            per_slug, grand = run_frames(fmap, "haircut")
            improvements.append(grand["net_pnl_usd"] - none_net)
            for slug in UNDERLYINGS:
                slug_improvements[slug].append(
                    per_slug[slug]["net_pnl_usd"] - none_net_slug[slug])
        real_impr = (out["real"]["haircut"][variant]["combined"]["net_pnl_usd"]
                     - none_net)
        summary = pl.distribution_summary(improvements, real_impr)
        slug_summaries = {
            s: pl.distribution_summary(
                slug_improvements[s],
                out["real"]["haircut"][variant][s]["net_pnl_usd"] - none_net_slug[s])
            for s in UNDERLYINGS
        }
        out["placebos"][variant] = {
            "seed": seed, "n_draws": pl.N_DRAWS,
            "improvement_usd": [round(v, 2) for v in improvements],
            "per_underlying_improvement_usd": {
                s: [round(v, 2) for v in slug_improvements[s]] for s in UNDERLYINGS},
            "summary": summary, "per_underlying_summary": slug_summaries,
        }
        print(f"PLACEBO {variant}: real_improvement=${real_impr:.2f} "
              f"placebo mean=${summary['mean']:.2f} sd=${summary['sd']:.2f} "
              f"p50=${summary['p50']:.2f} p95=${summary['p95']:.2f} "
              f"max=${summary['max']:.2f} pct_rank={summary['percentile_rank']:.1f} "
              f"emp_p={summary['empirical_p_ge']:.4f} "
              f"frac_pos={summary['frac_placebo_positive']:.2f}")
        for slug, s in slug_summaries.items():
            print(f"PLACEBO {variant} {slug}: real_improvement=${s['observed']:.2f} "
                  f"placebo mean=${s['mean']:.2f} p95=${s['p95']:.2f} "
                  f"pct_rank={s['percentile_rank']:.1f} emp_p={s['empirical_p_ge']:.4f}")

    # ---- gate (dir3 only, per CALIBRATION.md) ----
    d = out["placebos"]["dir3"]["summary"]
    gate = pl.evaluate_gate(d["observed"], d["p95"])
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE dir3: real_improvement=${d['observed']:.2f} "
          f"placebo_p95=${d['p95']:.2f} verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
