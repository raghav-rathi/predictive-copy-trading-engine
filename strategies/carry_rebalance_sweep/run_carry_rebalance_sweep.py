"""Run the carry rebalance/rotation frequency sweep (batch 64).

Usage (repo root):
    python3 strategies/carry_rebalance_sweep/run_carry_rebalance_sweep.py
Paper only; local funding CSVs, no network.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_rebalance_sweep.rebalance import run_sweep  # noqa: E402


def main() -> int:
    res = run_sweep()
    w, b = res["window"], res["baseline_replication_batch62"]
    print(f"carry_rebalance_sweep window {w['start']} .. {w['end_exclusive']} "
          f"({w['hours']}h) $10k, rotation to highest trailing-168h funding")
    print(f"baseline replication (batch-62 window): basket net APR @2% drag "
          f"={b['basket_net_apr_drag2_pct']:.2f}% vs target "
          f"{b['batch62_target_pct']:.2f}% (delta {b['delta_pp']:+.3f}pp)")
    for name, book in res["books"].items():
        s = book["scenarios"]
        occ = " ".join(f"{c}={100*v:.0f}%"
                       for c, v in book["occupancy"].items())
        print(f"{name}: gross=${book['gross_funding_usd']:.2f} "
              f"grossAPR={book['gross_apr_pct']:.2f}% "
              f"rotations={book['rotations']} switches={book['switches']} "
              f"rotCost=${book['rotation_cost_usd']:.2f} "
              f"netAPR drag0={s['drag_0pct']['net_apr_pct']:.2f}% "
              f"drag2={s['drag_2pct']['net_apr_pct']:.2f}% "
              f"drag5={s['drag_5pct']['net_apr_pct']:.2f}% "
              f"net$@2%=${s['drag_2pct']['net_usd']:.2f} "
              f"sharpe={book['hourly_net_at_gate_drag']['sharpe_annualised']:.1f} "
              f"maxDD=${book['hourly_net_at_gate_drag']['max_dd_usd']:.2f} "
              f"occupancy[{occ}] basketHrs={100*book['basket_hours_share']:.1f}%")
    g = res["gate"]
    print("uplift vs never @2% drag: " + " ".join(
        f"{k}={v:+.2f}pp" for k, v in g["uplift_pp_vs_never"].items()))
    print(f"GATE: best={g['best_frequency']} uplift={g['best_uplift_pp']:+.2f}pp "
          f"(> +0.50pp required) verdict={res['verdict']}")
    out = Path(__file__).resolve().parent / "results.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
