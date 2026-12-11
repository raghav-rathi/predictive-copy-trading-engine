"""Runner for selection_correction (batch 62 multiple-testing audit).

Paper only. Two inputs:
(1) batch-61 sign-flip p-values read verbatim from
    strategies/winner_placebo/results.json (combined / dow / hammer);
(2) the current-window dow+hammer trade set, re-extracted exactly as
    in winner_placebo's runner (data/candles/{BTC,ETH,HYPE}_1h.csv,
    t in [1773525600000, 1796997600000), cascade_filter_v2 risk
    configs: maker-haircut 9bp RT primary, taker 11bp sensitivity) --
    used for headline metrics, observed t-statistics, and the
    magnitudes of the best-of-N null simulation.

Diagnostic on the same trade set as winner_placebo/winner_subperiod:
NOT double-counted as new alpha.

Gate (CALIBRATION.md, pre-registered): PASS only if the combined
Bonferroni-adjusted p < 0.05 at 678 trials.

Usage (from repo root):
    python3 strategies/selection_correction/run_selection_correction.py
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
from strategies.selection_correction import correction as corr
from strategies.selection_correction import risk as cfg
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
    return df[(df["t"] >= cfg.START_MS) & (df["t"] < cfg.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def extract(model: str):
    """Returns ({slug: metrics}, combined metrics, {slug: trade PnLs})."""
    per_slug, all_pairs, pnls = {}, [], {}
    for slug, u in UNDERLYINGS.items():
        pairs, slug_pnls = [], []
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
                slug_pnls.extend(res.trades["net_pnl"].tolist())
        per_slug[slug] = pl.combine_results(pairs)
        all_pairs.extend(pairs)
        pnls[slug] = slug_pnls
    return per_slug, pl.combine_results(all_pairs), pnls


def main() -> None:
    # ---- (1) batch-61 p-values, verbatim ----
    wp_path = os.path.join(REPO_ROOT, "strategies", "winner_placebo", "results.json")
    with open(wp_path) as f:
        wp = json.load(f)
    pvalues = {label: float(wp["sign_flip"][label]["p_mean"])
               for label in ("day_of_week_effect", "hammer", "combined")}
    print("BATCH61 sign-flip p: " + " ".join(f"{k}={v:.6f}" for k, v in pvalues.items()))

    # ---- (2) current-window trade set (diagnostic, not double-counted) ----
    headline, haircut_pnls = {}, {}
    for model in ("haircut", "taker"):
        per_slug, grand, pnls = extract(model)
        headline[model] = {**per_slug, "combined": grand}
        if model == "haircut":
            haircut_pnls = pnls
        for slug in UNDERLYINGS:
            print(_row(f"REAL {model} {slug} COMBINED", per_slug[slug]))
        print(_row(f"REAL {model} BOTH COMBINED", grand))

    pooled = haircut_pnls["day_of_week_effect"] + haircut_pnls["hammer"]
    observed_t = {slug: corr.t_stat(p) for slug, p in haircut_pnls.items()}
    observed_t["combined"] = corr.t_stat(pooled)
    print("OBSERVED t (haircut, current window): "
          + " ".join(f"{k}={v:.3f}" for k, v in observed_t.items()))

    # ---- sensitivity table ----
    table = corr.sensitivity_table(pvalues, cfg.TRIAL_COUNTS, cfg.ALPHA)
    for row in table:
        print(f"TRIALS m={row['trials']}: E[FP]={row['expected_false_positives']:.1f} "
              f"P(>=1 FP)={row['prob_at_least_one_false_positive']:.4f} "
              + " ".join(
                  f"{label}[bonf={v['bonferroni_p']:.4f} bh={v['bh_best_case_q']:.4f} "
                  f"sidak={v['familywise_sidak_p']:.4f}]"
                  for label, v in row["per_label"].items()))

    # ---- best-of-N null simulation ----
    sim = corr.simulate_best_of_n(pooled, cfg.TRIAL_COUNTS,
                                  n_reps=cfg.SIM_REPS, seed=cfg.SIM_SEED,
                                  observed_t=observed_t["combined"])
    for m, s in sim["by_trials"].items():
        print(f"BEST-OF-{m} null max_t: mean={s['max_t']['mean']:.3f} "
              f"p50={s['max_t']['p50']:.3f} p95={s['max_t']['p95']:.3f} "
              f"p99={s['max_t']['p99']:.3f} "
              f"P(max_t>=obs {observed_t['combined']:.3f})="
              f"{s['max_t']['empirical_p_ge_observed']:.4f} | "
              f"max|t| p95={s['max_abs_t']['p95']:.3f} "
              f"P(max|t|>=obs)={s['max_abs_t']['empirical_p_ge_observed']:.4f}")

    # ---- gate ----
    gate_row = next(r for r in table if r["trials"] == cfg.GATE_TRIALS)
    gate = corr.evaluate_gate(gate_row["per_label"]["combined"]["bonferroni_p"],
                              cfg.GATE_ALPHA)
    gate["gate_trials"] = cfg.GATE_TRIALS
    verdict = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: combined Bonferroni p at {cfg.GATE_TRIALS} trials = "
          f"{gate['bonferroni_p_combined']:.4f} (< {cfg.GATE_ALPHA}: "
          f"{gate['passes']}) verdict={verdict}")

    out = {
        "unit": "selection_correction",
        "batch": 62,
        "diagnostic_not_double_counted": True,
        "window": {"start_ms": cfg.START_MS, "end_ms": cfg.END_MS},
        "cost_models": cfg.COST_MODELS,
        "headline_current_window": headline,
        "observed_t_haircut_current_window": observed_t,
        "batch61_sign_flip_p": pvalues,
        "batch61_window": wp["window"],
        "sensitivity": table,
        "null_simulation": sim,
        "gate": gate,
        "verdict": verdict,
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
