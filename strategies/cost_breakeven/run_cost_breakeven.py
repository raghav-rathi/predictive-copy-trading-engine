"""Backtest runner for cost_breakeven (batch 61).

Paper only. Loads data/candles/{BTC,ETH,HYPE}_1h.csv (repo-relative),
drops duplicate timestamps, filters to the fixed batch-61 window
t in [1773525600000, 1796911200000) (2026-03-14 22:00 UTC ->
2026-12-10 14:00 UTC exclusive), then re-runs both registry winners
(day_of_week_effect, hammer) per coin with use_funding=False and
$10k start equity per coin per strategy, sweeping the round-trip
cost from 0 to 60bp.

Cost split (see risk.py): maker fee fixed at 1.5bp/side, slippage /
adverse-selection haircut per side = RT/2 - 1.5bp. So 9bp RT is the
ledger haircut model (1.5 + 3.0 per side) and 11bp RT is the
taker-equivalent total. Grid: 0..60 step 3bp plus exactly 11bp,
then 0.5bp refinement inside each sign-change bracket; breakeven
by linear interpolation of net vs RT bp.

Gate (fixed before running, CALIBRATION.md): cost-robust only if
combined breakeven >= 25bp AND each underlying >= 15bp.

Usage (from repo root):
    python3 strategies/cost_breakeven/run_cost_breakeven.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd

from strategies.backtest import run_backtest
from strategies.cost_breakeven import risk as cb_risk
from strategies.cost_breakeven import sweep
from strategies.day_of_week_effect import indicators as dowe_ind
from strategies.day_of_week_effect import signals as dowe_sig
from strategies.hammer import indicators as hammer_ind
from strategies.hammer import signals as hammer_sig

START_MS = 1773525600000
END_MS = 1796911200000
COINS = ["BTC", "ETH", "HYPE"]
SLUGS = ["day_of_week_effect", "hammer"]
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

UNDERLYINGS = {
    "day_of_week_effect": (dowe_ind.add_indicators, dowe_sig.add_signals),
    "hammer": (hammer_ind.add_indicators, hammer_sig.add_signals),
}

COARSE_GRID_BP = [float(x) for x in range(0, 61, 3)] + [11.0]


def load_coin(coin: str) -> pd.DataFrame:
    path = os.path.join(REPO_ROOT, "data", "candles", f"{coin}_1h.csv")
    df = pd.read_csv(path)
    df = df.drop_duplicates("t", keep="first").sort_values("t").reset_index(drop=True)
    df = df[(df["t"] >= START_MS) & (df["t"] < END_MS)].reset_index(drop=True)
    return df


def _prepare_frames():
    """Signal frames per (slug, coin), built once and reused per cost."""
    frames = {}
    bars = {}
    for coin in COINS:
        raw = load_coin(coin)
        bars[coin] = len(raw)
        for slug, (add_ind, add_sig) in UNDERLYINGS.items():
            frames[(slug, coin)] = add_sig(add_ind(raw))
    return frames, bars


def _summed_equity(results, frames, slug=None):
    """Sum $10k equity curves (one slug, or both if slug is None)."""
    slugs = [slug] if slug else SLUGS
    curves = []
    for s in slugs:
        for coin in COINS:
            eq = results[(s, coin)].equity.copy()
            eq.index = frames[(s, coin)]["t"].to_numpy()
            curves.append(eq)
    union = sorted(set().union(*[set(c.index) for c in curves]))
    summed = pd.Series(0.0, index=union)
    for c in curves:
        summed = summed + c.reindex(union).ffill().fillna(10_000.0)
    return summed


def run_at_rt(frames, rt_bp: float) -> dict:
    """Full re-run of both underlyings x 3 coins at one RT cost."""
    results = {}
    for slug in SLUGS:
        risk = cb_risk.risk_for_rt(slug, rt_bp)
        for coin in COINS:
            results[(slug, coin)] = run_backtest(
                frames[(slug, coin)], risk, coin=coin, interval="1h",
                warmup=cb_risk.WARMUPS[slug], use_funding=False,
            )
    out = {"rt_bp": rt_bp,
           "slippage_bp_per_side": cb_risk.slippage_bp_per_side(rt_bp)}
    for slug in SLUGS + ["combined"]:
        slugs = [slug] if slug != "combined" else SLUGS
        trade_frames = [results[(s, c)].trades for s in slugs for c in COINS]
        nonempty = [t for t in trade_frames if len(t)]
        trades = (pd.concat(nonempty, ignore_index=True)
                  if nonempty else pd.DataFrame())
        summary = sweep.summarise_trades(trades)
        sharpe, max_dd = sweep.sharpe_maxdd(
            _summed_equity(results, frames, None if slug == "combined" else slug))
        summary["sharpe"] = sharpe
        summary["max_dd_pct"] = max_dd
        out[slug] = summary
    # Per-coin detail (kept for the 9/11bp reference points).
    out["per_coin"] = {}
    for slug in SLUGS:
        out["per_coin"][slug] = {}
        for coin in COINS:
            res = results[(slug, coin)]
            s = sweep.summarise_trades(res.trades)
            s["sharpe"], s["max_dd_pct"] = sweep.sharpe_maxdd(res.equity)
            out["per_coin"][slug][coin] = s
    return out


def _row(label, m):
    return (
        f"{label}: trades={m['trades']} wins={m['wins']} "
        f"win%={100 * m['win_rate']:.1f} net=${m['net_pnl_usd']:.2f} "
        f"gross=${m['gross_pnl_usd']:.2f} fees=${m['total_fees_usd']:.2f} "
        f"PF={m['profit_factor']:.2f} sharpe={m['sharpe']:.2f} "
        f"maxDD={m['max_dd_pct']:.1f}% expectancy=${m['expectancy_usd']:.2f} "
        f"({m['expectancy_bp_per_trade']:.1f}bp/trade)"
    )


def main() -> None:
    frames, bars = _prepare_frames()
    print(f"bars: {bars} window=[{START_MS}, {END_MS})")

    points = {}  # rt_bp -> run_at_rt output (without per_coin except refs)

    def ensure(rt_bp):
        rt_bp = round(float(rt_bp), 4)
        if rt_bp not in points:
            points[rt_bp] = run_at_rt(frames, rt_bp)
        return points[rt_bp]

    for rt in sorted(set(COARSE_GRID_BP)):
        ensure(rt)

    # 0.5bp refinement inside each series' sign-change bracket.
    for slug in SLUGS + ["combined"]:
        bracket = sweep.sign_change_bracket(
            [(rt, p[slug]["net_pnl_usd"]) for rt, p in points.items()])
        if bracket is not None:
            rt_lo, _, rt_hi, _ = bracket
            rt = rt_lo + 0.5
            while rt < rt_hi:
                ensure(rt)
                rt += 0.5

    series = {}
    breakevens = {}
    for slug in SLUGS + ["combined"]:
        pts = sorted((rt, p[slug]["net_pnl_usd"]) for rt, p in points.items())
        be = sweep.breakeven_rt_bp(pts)
        # Still positive at 60bp -> breakeven beyond the sweep: +inf
        # for gate purposes, reported as >60.
        be_for_gate = be
        if be is None and pts and pts[-1][1] > 0:
            be_for_gate = float("inf")
        breakevens[slug] = be_for_gate
        ref9 = points[9.0][slug]
        ref11 = points[11.0][slug]
        series[slug] = {
            "breakeven_rt_bp": be,
            "breakeven_beyond_60bp": bool(be is None and pts[-1][1] > 0),
            **sweep.margin_of_safety(be),
            "at_9bp": ref9,
            "at_11bp": ref11,
            "curve": [
                {"rt_bp": rt, "net_pnl_usd": points[rt][slug]["net_pnl_usd"],
                 "trades": points[rt][slug]["trades"]}
                for rt, _ in pts
            ],
        }
        be_txt = f"{be:.2f}bp" if be is not None else (
            ">60bp" if pts[-1][1] > 0 else "none (negative at 0bp)")
        print(f"BREAKEVEN {slug}: {be_txt} "
              f"margin_vs_9bp={series[slug]['margin_bp']} "
              f"multiple={series[slug]['margin_multiple']}")
        print(_row(f"  {slug} @9bp", ref9))
        print(_row(f"  {slug} @11bp", ref11))

    for rt in sorted(points):
        p = points[rt]
        print(f"RT {rt:5.1f}bp slip/side={p['slippage_bp_per_side']:+.2f}bp "
              f"dow_net=${p['day_of_week_effect']['net_pnl_usd']:.2f} "
              f"hammer_net=${p['hammer']['net_pnl_usd']:.2f} "
              f"combined_net=${p['combined']['net_pnl_usd']:.2f}")

    gate = sweep.evaluate_gate(breakevens)
    print(f"GATE: {gate} verdict={'PASS' if gate['passes'] else 'FAIL'}")

    out = {
        "window": {"start_ms": START_MS, "end_ms": END_MS, "bars": bars},
        "cost_split": (
            "maker fee fixed 1.5bp/side; slippage/haircut per side = "
            "RT_bp/2 - 1.5 (negative below 3bp RT = better-than-mid "
            "fill anchor). 9bp RT = haircut model; 11bp RT = "
            "taker-equivalent total."
        ),
        "grid_rt_bp": sorted(points),
        "series": series,
        "per_coin_at_9bp": points[9.0]["per_coin"],
        "per_coin_at_11bp": points[11.0]["per_coin"],
        "gate": gate,
        "verdict": "PASS" if gate["passes"] else "FAIL",
    }
    results_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "results.json")
    with open(results_path, "w") as f:
        json.dump(out, f, indent=2, default=str)
    print(f"Wrote {results_path} ({os.path.getsize(results_path)} bytes)")


if __name__ == "__main__":
    main()
