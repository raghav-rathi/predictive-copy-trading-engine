"""Runner for drawdown_circuit_breaker (batch 62 diagnostic).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
filters to t in [1773525600000, 1796997600000), runs the two registry
winners under the maker-haircut 9bp RT cost model
(cascade_filter_v2/risk.py configs), pools closed trades
chronologically by entry time, and applies the pre-registered
threshold x cooldown breaker grid vs the no-breaker baseline.
Diagnostic overlay only, not double-counted.

Gate (CALIBRATION.md, pre-registered): PASS only if some cell cuts
maxDD >= 30% relative while retaining >= 80% of baseline net.

Usage (from repo root):
    python3 strategies/drawdown_circuit_breaker/run_drawdown_circuit_breaker.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.drawdown_circuit_breaker import breaker as B
from strategies.drawdown_circuit_breaker import risk as unit_risk
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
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
    return df[(df["t"] >= B.START_MS) & (df["t"] < B.END_MS)].reset_index(drop=True)


def main() -> None:
    trade_frames, pairs = [], []
    for slug, cfg in UNDERLYINGS.items():
        for coin in B.COINS:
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
    print(f"BASELINE combined (MTM basis): trades={combined['trades']} "
          f"net=${combined['net_pnl_usd']:.2f} gross=${combined['gross_pnl_usd']:.2f} "
          f"fees=${combined['total_fees_usd']:.2f} PF={combined['profit_factor']:.2f} "
          f"sharpe={combined['sharpe']:.2f} maxDD={combined['max_dd_pct']:.2f}% "
          f"win%={100 * combined['win_rate']:.1f}")

    trades = pd.concat(trade_frames, ignore_index=True)
    trades = trades.sort_values(["entry_t", "exit_t", "slug", "coin"]).reset_index(drop=True)
    entry_t = trades["entry_t"].to_numpy()
    exit_t = trades["exit_t"].to_numpy()
    net_pnl = trades["net_pnl"].to_numpy(float)

    base = B.baseline(entry_t, exit_t, net_pnl)
    print(f"BASELINE no-breaker (realized basis): trades={base['trades_taken']} "
          f"net=${base['net_pnl_usd']:.2f} maxDD={base['max_dd_pct']:.2f}% "
          f"end_equity=${base['end_equity_usd']:.2f}")

    cells = []
    for threshold in B.THRESHOLDS:
        for cooldown in B.COOLDOWN_DAYS:
            cell = B.simulate_breaker(entry_t, exit_t, net_pnl, threshold, cooldown)
            cell.pop("taken_mask")
            dd_cut = (1 - abs(cell["max_dd_pct"]) / abs(base["max_dd_pct"])) * 100 \
                if base["max_dd_pct"] else 0.0
            net_retained = cell["net_pnl_usd"] / base["net_pnl_usd"] * 100 \
                if base["net_pnl_usd"] else 0.0
            cell["maxdd_cut_pct_relative"] = dd_cut
            cell["net_retained_pct"] = net_retained
            cells.append(cell)
            print(f"CELL thr={threshold:.0%} cooldown={cooldown}d "
                  f"net=${cell['net_pnl_usd']:.2f} ({net_retained:.1f}% retained) "
                  f"maxDD={cell['max_dd_pct']:.2f}% (cut {dd_cut:.1f}% rel) "
                  f"taken={cell['trades_taken']} skipped={cell['trades_skipped']} "
                  f"halts={cell['halts']} halted_days={cell['time_halted_days']:.1f}")

    gate = B.evaluate_gate(cells, base["net_pnl_usd"], base["max_dd_pct"])
    verdict = "PASS" if gate["passes"] else "FAIL"
    print(f"GATE qualifying_cells={gate['qualifying_cells']} verdict={verdict}")

    out = {
        "unit": "drawdown_circuit_breaker", "batch": 62,
        "diagnostic_not_double_counted": True,
        "window": {"start_ms": B.START_MS, "end_ms": B.END_MS},
        "cost_model": "maker 0.015%/side + 0.03% haircut/side = 9bp RT",
        "baseline_combined_mtm": combined,
        "baseline_no_breaker_realized": base,
        "grid": {"thresholds": list(B.THRESHOLDS),
                 "cooldown_days": list(B.COOLDOWN_DAYS)},
        "cells": cells,
        "gate": gate, "verdict": verdict,
        "caveat": "Batch 61 portfolio_overlay FAILED its gate; this is the "
                  "entry-level variant. Realized-equity DD understates MTM DD. "
                  "In-sample, selection-biased underlyings. Paper only.",
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
