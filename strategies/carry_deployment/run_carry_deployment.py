"""Run the always-on carry deployment audit (batch 62).

Usage (repo root):
    python3 strategies/carry_deployment/run_carry_deployment.py \
        [--out strategies/carry_deployment/results.json] \
        [--funding-dir data/funding]
Paths default repo-relative (resolved from this file), never CWD.
Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_deployment.deployment import FUNDING_DIR, run_audit  # noqa: E402


def _row(a: dict) -> str:
    s = a["scenarios"]
    w7, w30 = a["worst_rolling"]["7d"], a["worst_rolling"]["30d"]
    neg = a["negative_episodes"]
    return (
        f"{a['label']}: hours={a['hours_in_window']} posShare={a['positive_share']:.3f} "
        f"gross=${a['gross_funding_usd']:.2f} grossAPR={a['gross_apr_pct']:.2f}% "
        f"RTcost=${a['round_trip_cost_usd']:.2f} (drag {a['round_trip_apr_drag_pct']:.3f}%APR) "
        f"netAPR drag0={s['drag_0pct']['net_apr_pct']:.2f}% "
        f"drag2={s['drag_2pct']['net_apr_pct']:.2f}% "
        f"drag5={s['drag_5pct']['net_apr_pct']:.2f}% "
        f"net$@2%=${s['drag_2pct']['net_usd']:.2f}\n"
        f"  hourly@2%: exp=${a['hourly_net_at_gate_drag']['expectancy_usd_per_day']:.2f}/day "
        f"posHours={a['hourly_net_at_gate_drag']['positive_hour_share']:.3f} "
        f"sharpe={a['hourly_net_at_gate_drag']['sharpe_annualised']:.2f} "
        f"maxDD=${a['hourly_net_at_gate_drag']['max_dd_usd']:.2f} "
        f"({a['hourly_net_at_gate_drag']['max_dd_pct_of_notional']:.2f}%)\n"
        f"  negStreak: longest={neg['longest_hours']}h ({neg['longest_days']:.1f}d) "
        f"{neg['start']}..{neg['end_exclusive']} cum={neg['cum_funding_pct_of_notional']:.3f}% "
        f"negShare={neg['negative_share']:.3f}\n"
        f"  worst7d: ${w7['funding_usd']:.2f} ({w7['funding_pct_of_notional']:.3f}%, "
        f"{w7['funding_apr_pct']:.2f}%APR) {w7['start']} net@2%=${w7['net_after_gate_drag_usd']:.2f}\n"
        f"  worst30d: ${w30['funding_usd']:.2f} ({w30['funding_pct_of_notional']:.3f}%, "
        f"{w30['funding_apr_pct']:.2f}%APR) {w30['start']} "
        f"net@2%=${w30['net_after_gate_drag_usd']:.2f} "
        f"({w30['net_after_gate_drag_pct']:.3f}% of capital)\n"
        f"  basis: -2%=${a['basis_stress']['shock_2pct']['pnl_if_perp_richens_usd']:.0f} "
        f"-5%=${a['basis_stress']['shock_5pct']['pnl_if_perp_richens_usd']:.0f} per $10k "
        f"(recover 2%: {a['basis_stress']['shock_2pct']['years_of_gate_net_carry_to_recover']:.2f}y, "
        f"5%: {a['basis_stress']['shock_5pct']['years_of_gate_net_carry_to_recover']:.2f}y of gate net carry)\n"
        f"  leverage: 1x margin=${a['leverage']['lev_1x']['perp_margin_usd']:.0f} "
        f"buffer={a['leverage']['lev_1x']['adverse_move_to_exhaust_margin_pct']:.0f}% "
        f"APRtotalCap={a['leverage']['lev_1x']['gate_net_apr_on_total_capital_pct']:.2f}% | "
        f"2x margin=${a['leverage']['lev_2x']['perp_margin_usd']:.0f} "
        f"buffer={a['leverage']['lev_2x']['adverse_move_to_exhaust_margin_pct']:.0f}% "
        f"APRtotalCap={a['leverage']['lev_2x']['gate_net_apr_on_total_capital_pct']:.2f}%"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_audit(args.funding_dir)
    w = res["window"]
    print(f"carry_deployment window {w['start']} .. {w['end_exclusive']} "
          f"({w['hours']:.0f}h) always-on short perp + long spot, $10k/coin")
    print("gate: basket net APR after 2% spot drag > 4.5% AND "
          "worst 30d net funding > -1% of capital")
    for coin in ("BTC", "ETH", "HYPE"):
        print(_row(res["per_coin"][coin]))
    print(_row(res["basket"]))
    g = res["gate"]
    print(f"GATE: basketNetAPR@2%={g['basket_net_apr_after_2pct_drag']:.2f}% "
          f"(>4.5: {g['basket_net_apr_gt_4p5']}) "
          f"worst30dNet={g['worst_30d_net_pct_of_capital']:.3f}% "
          f"(>-1: {g['worst_30d_net_gt_minus_1pct']}) verdict={res['verdict']}")
    print("NOTE: upper bound — realised spot basis PnL unmodelled; "
          "APR on total capital (spot+margin) reported per row.")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
