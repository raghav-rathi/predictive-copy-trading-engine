"""Runner for funding_overlay_winners (batch 62 diagnostic).

Paper only. Reuses winner_placebo's trade extraction exactly
(day_of_week_effect + hammer, cascade_filter_v2 haircut 9bp RT
configs, use_funding=False) over t in [1773525600000, 1796997600000),
joins hourly funding stamped at each trade's entry hour, splits by
paid-vs-received, and tests the pre-registered gated book
(skip entries paying > 0.001%/hr at entry).

DIAGNOSTIC: gated = ungated closed trades minus filtered ones;
no re-simulation. Not double-counted as a batch result.

Usage (repo root):
    python3 strategies/funding_overlay_winners/run_funding_overlay_winners.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.funding_overlay_winners import overlay as ov
from strategies.funding_overlay_winners import risk as R
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {"indicators": dowe_ind.add_indicators,
                           "signals": dowe_sig.add_signals,
                           "risk": R.RISK_DOWE_HAIRCUT},
    "hammer": {"indicators": hammer_ind.add_indicators,
               "signals": hammer_sig.add_signals,
               "risk": R.RISK_HAMMER_HAIRCUT},
}
SIGNAL_COLS = ("long_entry", "short_entry", "long_exit", "short_exit")


def load_candles(coin: str) -> pd.DataFrame:
    df = pd.read_csv(os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv"))
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= R.WINDOW_START_MS)
              & (df["t"] < R.WINDOW_END_MS)].reset_index(drop=True)


def load_funding(coin: str):
    df = pd.read_csv(os.path.join(REPO_ROOT, "data", "funding", f"{coin}_1h.csv"))
    df = df.sort_values("t").drop_duplicates(subset="t", keep="last")
    return (df["t"].to_numpy(dtype="int64"),
            df["funding_rate"].to_numpy(dtype=float))


def extract_trades() -> pd.DataFrame:
    """winner_placebo extraction: closed trades, haircut cost model."""
    rows = []
    for slug, cfg in UNDERLYINGS.items():
        for coin in R.COINS:
            df = cfg["signals"](cfg["indicators"](load_candles(coin)))
            for col in SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            res = run_backtest(df, cfg["risk"], coin=coin, interval="1h",
                               warmup=R.WARMUP[slug], use_funding=False)
            if len(res.trades):
                tr = res.trades.copy()
                tr["slug"], tr["coin"] = slug, coin
                rows.append(tr)
    return pd.concat(rows, ignore_index=True).sort_values("exit_t").reset_index(drop=True)


def _row(label: str, m: dict) -> str:
    return (f"{label}: trades={m['trades']} win%={100 * m['win_rate']:.1f} "
            f"net=${m['net_pnl_usd']:.2f} gross=${m['gross_pnl_usd']:.2f} "
            f"fees=${m['fees_usd']:.2f} PF={m['profit_factor']:.2f} "
            f"expectancy=${m['expectancy_usd']:.2f} maxDD=${m['max_dd_usd']:.2f} "
            f"estHoldFunding=${m['est_hold_funding_usd']:.2f}")


def main() -> None:
    trades = extract_trades()
    funding = {c: load_funding(c) for c in R.COINS}
    ann = ov.annotate_trades(trades, funding, hour_offset=0)
    ann_prior = ov.annotate_trades(trades, funding, hour_offset=-1)
    print(f"trades={len(ann)} missing_entry_funding="
          f"{int((ann['funding_bucket'] == 'missing').sum())} "
          f"threshold_paid>{R.PAID_THRESHOLD_PER_HOUR:.1e}/hr (0.001%/hr)")

    out = {
        "window": {"start_ms": R.WINDOW_START_MS, "end_ms": R.WINDOW_END_MS},
        "cost_model": "maker-haircut 9bp RT (cascade_filter_v2 configs); "
                      "funding excluded from net, joined as diagnostic",
        "paid_threshold_per_hour": R.PAID_THRESHOLD_PER_HOUR,
        "diagnostic_only": True,
        "combined": ov.analyse(ann),
        "per_slug": {s: ov.analyse(ann[ann["slug"] == s]) for s in UNDERLYINGS},
        "per_coin": {c: ov.analyse(ann[ann["coin"] == c]) for c in R.COINS},
        "per_side": {s: ov.analyse(ann[ann["side"] == s])
                     for s in ("long", "short")},
        "prior_hour_sensitivity_combined": ov.analyse(ann_prior),
    }
    comb = out["combined"]
    print(_row("COMBINED ungated", comb["ungated"]))
    print(_row("COMBINED gated  ", comb["gated"]))
    for name, m in comb["buckets"].items():
        print(_row(f"  bucket {name}", m))
    for slug in UNDERLYINGS:
        print(_row(f"{slug} ungated", out["per_slug"][slug]["ungated"]))
        print(_row(f"{slug} gated  ", out["per_slug"][slug]["gated"]))
    for coin in R.COINS:
        print(_row(f"{coin} ungated", out["per_coin"][coin]["ungated"]))
        print(_row(f"{coin} gated  ", out["per_coin"][coin]["gated"]))
    for side in ("long", "short"):
        print(_row(f"{side} ungated", out["per_side"][side]["ungated"]))
        print(_row(f"{side} gated  ", out["per_side"][side]["gated"]))
    sens = out["prior_hour_sensitivity_combined"]
    print(_row("PRIOR-HOUR ungated", sens["ungated"]))
    print(_row("PRIOR-HOUR gated  ", sens["gated"]))

    gate = comb["gate"]
    out["gate"] = gate
    out["verdict"] = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE: gatedNet=${comb['gated']['net_pnl_usd']:.2f} vs "
          f"ungatedNet=${comb['ungated']['net_pnl_usd']:.2f} "
          f"({gate['gated_net_gt_ungated']}) gatedExp="
          f"${comb['gated']['expectancy_usd']:.2f} vs ungatedExp="
          f"${comb['ungated']['expectancy_usd']:.2f} "
          f"({gate['gated_expectancy_gt_ungated']}) verdict={out['verdict']}")
    print("NOTE: diagnostic post-hoc filter on selected winners; "
          "not a re-simulation, not double-counted.")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
