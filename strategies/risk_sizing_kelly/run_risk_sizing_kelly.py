"""Runner for risk_sizing_kelly (batch 62 diagnostic).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796997600000), runs the two registry
winners under the maker-haircut 9bp RT cost model
(cascade_filter_v2/risk.py configs), pools closed trades
chronologically by exit time, and computes Kelly sizing + seeded
bootstrap growth/ruin. Diagnostic only, not double-counted.

Gate (CALIBRATION.md, pre-registered): PASS only if half-Kelly
bootstrap ruin prob (DD > 30%) < 1% AND half-Kelly median terminal
growth > current-size median.

Usage (from repo root):
    python3 strategies/risk_sizing_kelly/run_risk_sizing_kelly.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import numpy as np
import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
from strategies.risk_sizing_kelly import kelly as K
from strategies.risk_sizing_kelly import risk as unit_risk
from strategies.winner_placebo import placebo as pl

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": {"indicators": dowe_ind.add_indicators,
                           "signals": dowe_sig.add_signals},
    "hammer": {"indicators": hammer_ind.add_indicators,
               "signals": hammer_sig.add_signals},
}


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= K.START_MS) & (df["t"] < K.END_MS)].reset_index(drop=True)


def main() -> None:
    trade_frames, pairs = [], []
    for slug, cfg in UNDERLYINGS.items():
        for coin in K.COINS:
            df = cfg["signals"](cfg["indicators"](load_coin(coin)))
            for col in pl.SIGNAL_COLS:
                df[col] = df[col].fillna(False).astype(bool)
            res = run_backtest(df, unit_risk.RISKS[slug], coin=coin, interval="1h",
                               warmup=unit_risk.WARMUPS[slug], use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
            if len(res.trades):
                tr = res.trades.copy()
                tr["slug"], tr["coin"] = slug, coin
                trade_frames.append(tr)
    combined = pl.combine_results(pairs)
    print(f"BASELINE combined: trades={combined['trades']} "
          f"net=${combined['net_pnl_usd']:.2f} gross=${combined['gross_pnl_usd']:.2f} "
          f"fees=${combined['total_fees_usd']:.2f} PF={combined['profit_factor']:.2f} "
          f"sharpe={combined['sharpe']:.2f} maxDD={combined['max_dd_pct']:.2f}% "
          f"win%={100 * combined['win_rate']:.1f}")

    trades = pd.concat(trade_frames, ignore_index=True)
    trades = trades.sort_values(["exit_t", "entry_t", "slug", "coin"]).reset_index(drop=True)
    returns = trades["net_pnl"].to_numpy(float) / K.BOOK_CAPITAL_USD
    n = len(returns)
    window_years = (K.END_MS - K.START_MS) / (365.25 * 24 * 3600 * 1000)

    f_mv = K.kelly_mean_var(returns)
    f_emp = K.kelly_empirical(returns)
    print(f"RETURNS n={n} mean={returns.mean():.6f} sd={returns.std(ddof=1):.6f} "
          f"min={returns.min():.6f} max={returns.max():.6f}")
    print(f"KELLY mean/var f*={f_mv:.4f}x empirical f*={f_emp:.4f}x "
          f"half={f_emp / 2:.4f}x quarter={f_emp / 4:.4f}x "
          f"log-growth/trade at f*_emp={K.log_growth(returns, f_emp):.6f} "
          f"at half={K.log_growth(returns, f_emp / 2):.6f} "
          f"at 1.0x={K.log_growth(returns, 1.0):.6f}")

    sizes = {"0.25x_current": 0.25, "0.5x_current": 0.5, "1.0x_current": 1.0,
             "quarter_kelly": f_emp / 4, "half_kelly": f_emp / 2,
             "full_kelly": f_emp}
    boot = K.bootstrap(returns, sizes)
    for label, s in boot.items():
        print(f"BOOT {label} size={s['size_multiplier']:.4f}x "
              f"median_growth={s['median_terminal_growth']:.4f} "
              f"p05={s['p05_terminal_growth']:.4f} p95={s['p95_terminal_growth']:.4f} "
              f"P(term<start)={s['prob_terminal_below_start']:.4f} "
              f"median_maxDD={100 * s['median_max_dd']:.2f}% "
              f"p95_maxDD={100 * s['p95_max_dd']:.2f}% "
              f"ruin(DD>30%)={s['ruin_prob_dd_gt_30pct']:.4f}")

    vt = K.vol_target_size(returns, window_years)
    print(f"VOLTARGET per-trade sd={vt['per_trade_sd']:.6f} "
          f"trades/yr={vt['trades_per_year']:.1f} "
          f"ann_vol@1.0x={100 * vt['ann_vol_at_current_size']:.2f}% "
          f"size_for_10pct_vol={vt['size_multiplier_for_target']:.4f}x")

    gate = K.evaluate_gate(boot["half_kelly"]["ruin_prob_dd_gt_30pct"],
                           boot["half_kelly"]["median_terminal_growth"],
                           boot["1.0x_current"]["median_terminal_growth"])
    verdict = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE half-Kelly ruin={boot['half_kelly']['ruin_prob_dd_gt_30pct']:.4f} "
          f"(<0.01: {gate['half_kelly_ruin_prob_lt_1pct']}) "
          f"half median={boot['half_kelly']['median_terminal_growth']:.4f} vs "
          f"current median={boot['1.0x_current']['median_terminal_growth']:.4f} "
          f"(gt: {gate['half_kelly_median_growth_gt_current']}) verdict={verdict}")

    out = {
        "unit": "risk_sizing_kelly", "batch": 62, "diagnostic_not_double_counted": True,
        "window": {"start_ms": K.START_MS, "end_ms": K.END_MS,
                   "window_years": window_years},
        "cost_model": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
        "baseline_combined": combined,
        "return_series": {
            "n_trades": int(n), "mean": float(returns.mean()),
            "sd": float(returns.std(ddof=1)), "min": float(returns.min()),
            "max": float(returns.max()),
            "per_underlying_trades": {s: int((trades["slug"] == s).sum())
                                      for s in UNDERLYINGS},
        },
        "kelly": {
            "f_star_mean_var": f_mv, "f_star_empirical": f_emp,
            "half_kelly": f_emp / 2, "quarter_kelly": f_emp / 4,
            "log_growth_per_trade": {
                "full_kelly": K.log_growth(returns, f_emp),
                "half_kelly": K.log_growth(returns, f_emp / 2),
                "quarter_kelly": K.log_growth(returns, f_emp / 4),
                "current_1.0x": K.log_growth(returns, 1.0),
            },
        },
        "bootstrap": {"n_paths": K.N_BOOTSTRAP, "seed": K.BOOTSTRAP_SEED,
                      "ruin_dd_threshold": K.RUIN_DD, "sizes": boot},
        "vol_target": vt,
        "gate": gate, "verdict": verdict,
        "caveat": "In-sample, selection-biased winner inputs; Kelly figures are "
                  "upper bounds. Sequential compounding of overlapping books "
                  "overstates growth/vol. Paper only.",
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
