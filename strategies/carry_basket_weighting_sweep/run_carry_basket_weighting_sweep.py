"""Run the carry_basket_weighting_sweep audit (batch 80).

Usage (repo root):
    python3 strategies/carry_basket_weighting_sweep/run_carry_basket_weighting_sweep.py
Paths default repo-relative (resolved from this file), never CWD.
Funding bound to t in [1773525600000, 1798552800000). Paper only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from strategies.carry_basket_weighting_sweep.weighting_sweep import run_audit, summary_lines  # noqa: E402
from strategies.carry_basket_weighting_sweep.funding_loader import FUNDING_DIR  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    ap.add_argument("--out", default=str(here / "results.json"))
    ap.add_argument("--funding-dir", default=str(FUNDING_DIR))
    args = ap.parse_args(argv)

    res = run_audit(args.funding_dir)
    print("carry_basket_weighting_sweep window 2026-03-14T22:00Z .. "
          "2026-12-29T14:00Z (exclusive), $30k basket, 9bp RT primary")
    print("gate: PASS iff best non-equal net APR beats equal by > 0.5pp "
          "after turnover costs")
    for line in summary_lines(res):
        print(line)
    print(f"GATE: verdict={res['verdict']} gate={res['gate']}")
    out = Path(args.out)
    os.makedirs(out.parent, exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    print(f"results written to {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
