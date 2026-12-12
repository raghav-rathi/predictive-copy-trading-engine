"""Run the carry stress audit (batch 63). Paper only.

Usage (repo root): python3 strategies/carry_stress/run_carry_stress.py
Funding window stated explicitly in output/results (batch-62 window,
cache ends 2026-12-11 13:00 UTC).
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_stress.stress import run_stress  # noqa: E402


def main() -> int:
    res = run_stress()
    w = res["window"]
    print(f"carry_stress funding window [{w['start_ms']}, {w['end_ms_exclusive']}) "
          f"({w['years']:.3f}y) — {w['note']}")
    for label, book in [(c, res["per_coin"][c]) for c in ("BTC", "ETH", "HYPE")] + \
                       [("BASKET", res["basket"])]:
        print(f"{label} hours={book['hours']}")
        for name, s in book["scenarios"].items():
            print(f"  {name}: netAPR={s['net_apr_pct']:.2f}% net=${s['net_usd']:.2f} "
                  f"grossAPR={s['gross_apr_pct']:.2f}% costs=${s['costs_usd']:.2f}")
    for label, halves in res["half_split_drag2"].items():
        print(f"HALF {label}: first netAPR={halves['first_half']['net_apr_pct']:.2f}% "
              f"({halves['first_half']['hours']}h) second "
              f"netAPR={halves['second_half']['net_apr_pct']:.2f}% "
              f"({halves['second_half']['hours']}h) @2% drag")
    g = res["gate"]
    print(f"GATE: stressed(x0.5 funding,5% drag) APR={g['stressed_apr_pct']:.2f}% "
          f"(>0: {g['stressed_apr_gt_0']}) unstressed APR={g['unstressed_apr_pct']:.2f}% "
          f"delta vs 5.18%={g['replication_delta_pp']:+.3f}pp "
          f"(within 0.25pp: {g['replicates_within_tol']}) verdict={res['verdict']}")
    out = Path(__file__).resolve().parent / "results.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
