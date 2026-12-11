"""Runner for winner_leave_one_out (batch 62 concentration audit).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796997600000), runs the two registry
winners (day_of_week_effect, hammer) unfiltered under the
maker-haircut 9bp RT cost model (cascade_filter_v2/risk.py configs;
taker 11bp as sensitivity on the baseline book only), pools the
closed trades, then re-slices that one trade set:

- leave-one-coin-out / leave-one-weekday-out (entry weekday, UTC) /
  leave-one-month-out (entry month, UTC) combined net;
- top-5/top-10 trade share of combined net;
- per-coin and per-weekday contribution tables.

All slices are diagnostics on the same trades — overlapping,
not additive, never double-counted. Exclusions are arithmetic on
closed trades, not reruns (see concentration.py).

Gate (CALIBRATION.md, pre-registered): PASS only if no single
exclusion flips combined net negative AND top-10 trades < 50%
of combined net.

Usage (from repo root):
    python3 strategies/winner_leave_one_out/run_winner_leave_one_out.py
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
from strategies.winner_leave_one_out import concentration as conc
from strategies.winner_leave_one_out import risk as loo_risk
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": loo_risk.RISK_DOWE_HAIRCUT,
        "risk_taker": loo_risk.RISK_DOWE_TAKER, "warmup": loo_risk.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": loo_risk.RISK_HAMMER_HAIRCUT,
        "risk_taker": loo_risk.RISK_HAMMER_TAKER, "warmup": loo_risk.WARMUP_HAMMER,
    },
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= conc.START_MS) & (df["t"] < conc.END_MS)].reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['total_fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"sharpe={m['sharpe']:.2f} maxDD={m['max_dd_pct']:.1f}% "
            f"expectancy=${m['expectancy_usd']:.2f}")


def main() -> None:
    frames = {}
    for slug, cfg in UNDERLYINGS.items():
        for coin in conc.COINS:
            df = cfg["signals"](cfg["indicators"](load_coin(coin)))
            for col in conc.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            frames[(slug, coin)] = df
    print("bars: " + " ".join(f"{c}={len(frames[('hammer', c)])}" for c in conc.COINS))

    def run_all(model: str):
        """Returns (per-slug combined, grand combined, pooled trades)."""
        per_slug, all_pairs, trade_frames = {}, [], []
        for slug, cfg in UNDERLYINGS.items():
            pairs = []
            for coin in conc.COINS:
                df = frames[(slug, coin)]
                risk = cfg["risk_haircut"] if model == "haircut" else cfg["risk_taker"]
                res = run_backtest(df, risk, coin=coin, interval="1h",
                                   warmup=cfg["warmup"], use_funding=False)
                pairs.append((df["t"].to_numpy(), res))
                if len(res.trades):
                    tr = res.trades.copy()
                    tr["underlying"] = slug
                    tr["coin"] = coin
                    trade_frames.append(tr)
            per_slug[slug] = combine_results(pairs)
            all_pairs.extend(pairs)
        pooled = (pd.concat(trade_frames, ignore_index=True)
                  if trade_frames else pd.DataFrame())
        return per_slug, combine_results(all_pairs), pooled

    out = {
        "window": {"start_ms": conc.START_MS, "end_ms": conc.END_MS},
        "cost_models": {
            "haircut": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
            "taker": "taker 0.045%/side + 0.01% slippage/side = 11bp RT",
        },
        "diagnostic_note": ("All leave-one-out/contribution/top-k slices re-cut "
                            "the SAME pooled haircut trades; they overlap and "
                            "are not additive or double-counted."),
        "baseline": {},
    }

    pooled = None
    for model in ("haircut", "taker"):
        per_slug, grand, trades = run_all(model)
        out["baseline"][model] = {**per_slug, "combined": grand}
        if model == "haircut":
            pooled = conc.annotate_trades(trades)
        for slug in UNDERLYINGS:
            print(_row(f"BASELINE {model} {slug} COMBINED", per_slug[slug]))
        print(_row(f"BASELINE {model} BOTH COMBINED", grand))

    # ---- concentration diagnostics (haircut pooled trades) ----
    months = sorted(pooled["entry_month"].unique())
    out["contribution"] = {
        "by_coin": conc.contribution_table(pooled, "coin", order=conc.COINS),
        "by_entry_weekday": conc.contribution_table(
            pooled, "entry_weekday", order=conc.WEEKDAYS),
        "by_entry_month": conc.contribution_table(
            pooled, "entry_month", order=months),
        "by_underlying": conc.contribution_table(
            pooled, "underlying", order=conc.UNDERLYINGS),
    }
    for key, label in (("by_coin", "COIN"), ("by_entry_weekday", "WEEKDAY"),
                       ("by_entry_month", "MONTH")):
        for group, m in out["contribution"][key].items():
            print(f"CONTRIB {label} {group}: trades={m['trades']} "
                  f"win%={100 * m['win_rate']:.1f} net=${m['net_pnl_usd']:.2f} "
                  f"share_of_net={100 * m['share_of_net']:.1f}% "
                  f"PF={m['profit_factor']:.2f} expectancy=${m['expectancy_usd']:.2f}")

    out["leave_one_out"] = {
        "coin": conc.leave_one_out(pooled, "coin", order=conc.COINS),
        "entry_weekday": conc.leave_one_out(
            pooled, "entry_weekday", order=conc.WEEKDAYS),
        "entry_month": conc.leave_one_out(
            pooled, "entry_month", order=months),
    }
    for key, label in (("coin", "COIN"), ("entry_weekday", "WEEKDAY"),
                       ("entry_month", "MONTH")):
        for group, r in out["leave_one_out"][key].items():
            print(f"LOO minus {label} {group}: removed {r['removed_trades']} trades "
                  f"(${r['removed_net_usd']:.2f}) kept trades={r['kept']['trades']} "
                  f"kept net=${r['kept']['net_pnl_usd']:.2f} "
                  f"kept PF={r['kept']['profit_factor']:.2f} "
                  f"kept expectancy=${r['kept']['expectancy_usd']:.2f}")

    out["top_k"] = conc.top_k_share(pooled, ks=(5, 10))
    for k in ("5", "10"):
        r = out["top_k"][k]
        print(f"TOP{k}: net=${r['top_k_net_usd']:.2f} "
              f"share_of_net={100 * r['share_of_net']:.1f}% "
              f"smallest=${r['smallest_in_top_k_usd']:.2f}")

    gate = conc.evaluate_gate(out["leave_one_out"],
                              out["top_k"]["10"]["share_of_net"])
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: no_flip={gate['no_single_exclusion_flips_net_negative']} "
          f"flips={gate['flipping_exclusions']} "
          f"top10_share={100 * gate['top10_share_of_net']:.1f}% "
          f"(<50%: {gate['top10_share_lt_50pct']}) verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
