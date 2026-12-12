"""Runner for winner_bootstrap (batch 63).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1797084000000), runs the two registry
winners (day_of_week_effect, hammer) under the maker-haircut 9bp RT
cost model (cascade_filter_v2/risk.py configs), pools the closed
trades, then:

(a) iid bootstrap (20,000 seeded draws): percentile CIs for
    expectancy and net, P(expectancy <= 0), pooled + per underlying;
(b) calendar-week block bootstrap (10,000 seeded draws) on the
    pooled book, preserving within-week dependence.

Gate (CALIBRATION.md, pre-registered): PASS only if the lower bound
of the 95% iid percentile CI for pooled expectancy is > $0.
Bootstrap does not fix selection (batch 62 Bonferroni p = 0.7457).

Usage (from repo root):
    python3 strategies/winner_bootstrap/run_winner_bootstrap.py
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
from strategies.winner_bootstrap import bootstrap as bs
from strategies.winner_bootstrap import risk as boot_risk
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {
        "indicators": dowe_ind.add_indicators, "signals": dowe_sig.add_signals,
        "risk_haircut": boot_risk.RISK_DOWE_HAIRCUT, "warmup": boot_risk.WARMUP_DOWE,
    },
    "hammer": {
        "indicators": hammer_ind.add_indicators, "signals": hammer_sig.add_signals,
        "risk_haircut": boot_risk.RISK_HAMMER_HAIRCUT, "warmup": boot_risk.WARMUP_HAMMER,
    },
}
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= bs.START_MS) & (df["t"] < bs.END_MS)].reset_index(drop=True)


def main() -> None:
    per_slug, all_pairs, trade_frames, bars = {}, [], [], {}
    for slug, cfg in UNDERLYINGS.items():
        pairs = []
        for coin in bs.COINS:
            raw = load_coin(coin)
            bars[coin] = len(raw)
            df = cfg["signals"](cfg["indicators"](raw))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            res = run_backtest(df, cfg["risk_haircut"], coin=coin, interval="1h",
                               warmup=cfg["warmup"], use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
            if len(res.trades):
                tr = res.trades.copy()
                tr["underlying"] = slug
                tr["coin"] = coin
                trade_frames.append(tr)
        per_slug[slug] = combine_results(pairs)
        all_pairs.extend(pairs)
    grand = combine_results(all_pairs)
    trades = pd.concat(trade_frames, ignore_index=True)
    print("bars: " + " ".join(f"{c}={bars[c]}" for c in bs.COINS))
    print(f"BASELINE haircut BOTH COMBINED: trades={grand['trades']} "
          f"win%={100 * grand['win_rate']:.1f} net=${grand['net_pnl_usd']:.2f} "
          f"gross=${grand['gross_pnl_usd']:.2f} fees=${grand['total_fees_usd']:.2f} "
          f"PF={grand['profit_factor']:.2f} sharpe={grand['sharpe']:.2f} "
          f"maxDD={grand['max_dd_pct']:.1f}% expectancy=${grand['expectancy_usd']:.2f}")

    out = {
        "window": {"start_ms": bs.START_MS, "end_ms": bs.END_MS},
        "cost_model": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
        "selection_caveat": ("Bootstrap conditions on the selected winners; "
                             "batch 62 Bonferroni p=0.7457 stands. A PASS is "
                             "not OOS evidence."),
        "bars": bars,
        "baseline_book": {**per_slug, "combined": grand},
        "observed": {},
        "iid_bootstrap": {},
        "block_bootstrap": {},
    }

    scopes = {slug: trades[trades["underlying"] == slug] for slug in UNDERLYINGS}
    scopes["combined"] = trades
    for label, tr in scopes.items():
        obs = bs.observed_stats(tr["net_pnl"].to_numpy())
        iid = bs.iid_bootstrap(tr["net_pnl"].to_numpy())
        out["observed"][label] = obs
        out["iid_bootstrap"][label] = iid
        lo, hi = iid["expectancy_ci95_usd"]
        nlo, nhi = iid["net_ci95_usd"]
        print(f"IID {label}: n={obs['n_trades']} exp=${obs['expectancy_usd']:.2f} "
              f"sd=${obs['sd_usd']:.2f} median=${obs['median_usd']:.2f} "
              f"CI95_exp=[${lo:.2f}, ${hi:.2f}] SE=${iid['expectancy_se_usd']:.2f} "
              f"P(exp<=0)={iid['p_expectancy_le_0']:.4f} "
              f"net=${obs['net_usd']:.2f} CI95_net=[${nlo:.2f}, ${nhi:.2f}]")

    # Block bootstrap: pooled (gated companion) + per underlying.
    for label, tr in scopes.items():
        blk = bs.block_bootstrap(tr["net_pnl"].to_numpy(),
                                 tr["entry_t"].to_numpy())
        out["block_bootstrap"][label] = blk
        lo, hi = blk["expectancy_ci95_usd"]
        nlo, nhi = blk["net_ci95_usd"]
        print(f"BLOCK {label}: weeks={blk['n_weeks']} "
              f"trades/week={blk['trades_per_week_mean']:.1f} "
              f"CI95_exp=[${lo:.2f}, ${hi:.2f}] SE=${blk['expectancy_se_usd']:.2f} "
              f"P(exp<=0)={blk['p_expectancy_le_0']:.4f} "
              f"CI95_net=[${nlo:.2f}, ${nhi:.2f}]")

    gate = bs.evaluate_gate(out["iid_bootstrap"]["combined"])
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: iid CI95 expectancy lower=${gate['expectancy_ci95_lower_usd']:.2f} "
          f"upper=${gate['expectancy_ci95_upper_usd']:.2f} "
          f"(lower>0: {gate['ci95_lower_gt_0']}) "
          f"P(exp<=0)={gate['p_expectancy_le_0']:.4f} verdict={out['verdict']}")

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
