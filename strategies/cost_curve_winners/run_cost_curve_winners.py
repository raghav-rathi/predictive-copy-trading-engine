"""Runner for cost_curve_winners (batch 63).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv, filters to
t in [1773525600000, 1797084000000), reruns both registry winners
per coin across the primary RT-cost grid 0,3,5,7,9,11,15,20,30bp
(full rerun per cost; sizing re-compounds), extends 35..50bp +
0.5bp refinement to bracket the breakeven for interpolation, and
recomputes the breakeven on batch 61's window for reconciliation
against its 45.44bp combined print. Cost split identical to
batch 61 (maker fee 1.5bp/side fixed, slippage = RT/2 - 1.5).
Gate pre-registered in CALIBRATION.md: PASS iff combined
breakeven >= 15bp.

Usage (from repo root):
    python3 strategies/cost_curve_winners/run_cost_curve_winners.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.cost_curve_winners import curve
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig
from strategies.winner_placebo.placebo import combine_results

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": (dowe_ind.add_indicators, dowe_sig.add_signals),
    "hammer": (hammer_ind.add_indicators, hammer_sig.add_signals),
}


def load_coin(coin: str, end_ms: int) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    return df[(df["t"] >= curve.START_MS) & (df["t"] < end_ms)].reset_index(drop=True)


def prepare_frames(end_ms: int):
    frames, bars = {}, {}
    for coin in curve.COINS:
        raw = load_coin(coin, end_ms)
        bars[coin] = len(raw)
        for slug, (add_ind, add_sig) in UNDERLYINGS.items():
            frames[(slug, coin)] = add_sig(add_ind(raw.copy()))
    return frames, bars


def run_at_rt(frames, rt_bp: float) -> dict:
    """Full rerun of both underlyings x 3 coins at one RT cost."""
    per_slug, all_pairs, pooled = {}, [], []
    for slug in UNDERLYINGS:
        pairs, sframes = [], []
        for coin in curve.COINS:
            df = frames[(slug, coin)]
            res = run_backtest(df, curve.risk_for_rt(slug, rt_bp), coin=coin,
                               interval="1h", warmup=curve.WARMUPS[slug],
                               use_funding=False)
            pairs.append((df["t"].to_numpy(), res))
            if len(res.trades):
                sframes.append(res.trades)
                pooled.append(res.trades)
        combined_slug = combine_results(pairs)
        trades = pd.concat(sframes, ignore_index=True) if sframes else pd.DataFrame()
        summ = curve.summarise_trades(trades)
        combined_slug["expectancy_bp_per_trade"] = summ["expectancy_bp_per_trade"]
        combined_slug["gross_bp_per_trade"] = summ["gross_bp_per_trade"]
        per_slug[slug] = combined_slug
        all_pairs.extend(pairs)
    combined = combine_results(all_pairs)
    trades = pd.concat(pooled, ignore_index=True) if pooled else pd.DataFrame()
    summ = curve.summarise_trades(trades)
    combined["expectancy_bp_per_trade"] = summ["expectancy_bp_per_trade"]
    combined["gross_bp_per_trade"] = summ["gross_bp_per_trade"]
    return {"rt_bp": rt_bp,
            "slippage_bp_per_side": curve.slippage_bp_per_side(rt_bp),
            **per_slug, "combined": combined}


def sweep(frames, grid) -> dict:
    """Run grid, extend/refine until combined sign change bracketed."""
    points = {}

    def ensure(rt):
        rt = round(float(rt), 4)
        if rt not in points:
            points[rt] = run_at_rt(frames, rt)
        return points[rt]

    for rt in grid:
        ensure(rt)
    # Pre-registered bracket extension, then 0.5bp refinement.
    for rt in curve.EXTENSION_GRID_BP:
        pts = [(r, p["combined"]["net_pnl_usd"]) for r, p in points.items()]
        if curve.sign_change_bracket(pts) is not None:
            break
        ensure(rt)
    bracket = curve.sign_change_bracket(
        [(r, p["combined"]["net_pnl_usd"]) for r, p in points.items()])
    if bracket is not None:
        rt = bracket[0] + 0.5
        while rt < bracket[2]:
            ensure(rt)
            rt += 0.5
    return points


def breakevens(points) -> dict:
    out = {}
    for slug in list(UNDERLYINGS) + ["combined"]:
        pts = [(rt, p[slug]["net_pnl_usd"]) for rt, p in points.items()]
        out[slug] = curve.breakeven_rt_bp(pts)
    return out


def main() -> None:
    frames, bars = prepare_frames(curve.END_MS)
    print(f"bars: {bars} window=[{curve.START_MS}, {curve.END_MS})")
    points = sweep(frames, curve.PRIMARY_GRID_BP)
    bes = breakevens(points)

    for rt in sorted(points):
        p = points[rt]
        tag = "primary" if rt in curve.PRIMARY_GRID_BP else "extension"
        c = p["combined"]
        print(f"RT {rt:5.1f}bp [{tag}] slip/side={p['slippage_bp_per_side']:+.2f}bp "
              f"trades={c['trades']} win%={100 * c['win_rate']:.1f} "
              f"net=${c['net_pnl_usd']:.2f} gross=${c['gross_pnl_usd']:.2f} "
              f"fees=${c['total_fees_usd']:.2f} PF={c['profit_factor']:.2f} "
              f"sharpe={c['sharpe']:.2f} maxDD={c['max_dd_pct']:.1f}% "
              f"exp=${c['expectancy_usd']:.2f} ({c['expectancy_bp_per_trade']:.1f}bp) "
              f"dow_net=${p['day_of_week_effect']['net_pnl_usd']:.2f} "
              f"hammer_net=${p['hammer']['net_pnl_usd']:.2f}")
    for slug, be in bes.items():
        print(f"BREAKEVEN {slug}: {be if be is None else round(be, 2)}bp")

    combined_pts = [(rt, p["combined"]["net_pnl_usd"]) for rt, p in points.items()]
    monotone = curve.is_monotone_decreasing(combined_pts)
    trade_counts = sorted({p["combined"]["trades"] for p in points.values()})
    print(f"monotone_decreasing={monotone} combined_trade_counts={trade_counts}")

    # Reconciliation: batch-61 window, same runner/model.
    frames61, bars61 = prepare_frames(curve.BATCH61_END_MS)
    points61 = sweep(frames61, curve.PRIMARY_GRID_BP)
    bes61 = breakevens(points61)
    print(f"RECON batch61-window bars={bars61} "
          f"combined_breakeven={bes61['combined']}bp "
          f"(batch61 print {curve.BATCH61_BREAKEVEN_BP}bp) "
          f"at_9bp_net=${points61[9.0]['combined']['net_pnl_usd']:.2f} "
          f"trades={points61[9.0]['combined']['trades']}")

    gate = curve.evaluate_gate(bes["combined"],
                               points[0.0]["combined"]["net_pnl_usd"])
    print(f"GATE: {gate} verdict={'PASS' if gate['passes'] else 'FAIL'}")

    out = {
        "window": {"start_ms": curve.START_MS, "end_ms": curve.END_MS, "bars": bars},
        "cost_split": ("maker fee fixed 1.5bp/side; slippage/haircut per side = "
                       "RT_bp/2 - 1.5 (identical to batch 61 cost_breakeven)"),
        "primary_grid_rt_bp": curve.PRIMARY_GRID_BP,
        "curve": [points[rt] for rt in sorted(points)],
        "breakeven_rt_bp": bes,
        "monotone_decreasing": monotone,
        "combined_trade_counts": trade_counts,
        "reconciliation_batch61": {
            "window_end_ms": curve.BATCH61_END_MS, "bars": bars61,
            "breakeven_rt_bp": bes61,
            "batch61_printed_combined_bp": curve.BATCH61_BREAKEVEN_BP,
            "at_9bp_combined": points61[9.0]["combined"],
        },
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {path} ({os.path.getsize(path)} bytes)")


if __name__ == "__main__":
    main()
