"""Run the carry frontier scan (batch 61).

Usage (repo root):
    python3 strategies/carry_frontier/run_frontier.py \
        [--out strategies/carry_frontier/results.json] \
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

from strategies.carry_frontier.frontier import FUNDING_DIR, run_scan  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_scan(args.funding_dir)
    w = res["window"]
    print(f"carry_frontier window {w['start']} .. {w['end_exclusive']} "
          f"({w['hours']:.0f}h) notional=$10,000 RT=11bp/episode")
    print("gate: net APR on TOTAL capital > 4.5% AND >= 30 deployed days")
    for coin, c in res["per_coin"].items():
        b = c["always_on_benchmark"]
        print(f"\n{coin}: eligible={c['eligible_hours']}h from "
              f"{c['first_eligible']} meanFundingAPR="
              f"{c['mean_funding_apr_pct_window']:.2f}% posShare="
              f"{c['positive_share_window']:.3f} maxTrail30d="
              f"{c['max_trailing30d_mean_apr_pct']:.2f}% alwaysOnNet="
              f"${b['net_usd']:.2f} ({b['net_apr_total_pct']:.2f}% total APR)")
        print(f"  {'thr':>5} {'pos':>5} {'depDays':>8} {'eps':>4} "
              f"{'gross$':>9} {'net$':>9} {'depAPR%':>8} {'totAPR%':>8} gate")
        for cell in c["cells"]:
            print(f"  {cell['threshold_apr_pct']:>4.0f}% "
                  f"{cell['positivity']:>5.2f} {cell['deployed_days']:>8.1f} "
                  f"{cell['episodes']:>4d} {cell['gross_funding_usd']:>9.2f} "
                  f"{cell['net_usd']:>9.2f} {cell['net_apr_deployed_pct']:>8.2f} "
                  f"{cell['net_apr_total_pct']:>8.2f} "
                  f"{'PASS' if cell['gate_pass'] else '-'}")
    gate = res["gate"]
    print(f"\nGATE: {'PASS' if gate['pass'] else 'FAIL'} "
          f"({len(gate['passing_cells'])} passing cells)")
    for p in gate["passing_cells"]:
        print(f"  {p['coin']} thr={p['threshold_apr_pct']:.0f}% "
              f"pos>{p['positivity']:.2f} depDays={p['deployed_days']:.1f} "
              f"net=${p['net_usd']:.2f} totAPR={p['net_apr_total_pct']:.2f}%")
    print("NOTE: frontier/falsification scan, not tuning; low-threshold "
          "passes are in-sample selection. Basis risk unmodelled = upper bound.")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
